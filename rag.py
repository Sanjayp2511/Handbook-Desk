"""Page-preserving PDF indexing, sparse retrieval and extractive answers."""
from collections import Counter
from dataclasses import dataclass
from io import BytesIO
import math
import re

from pypdf import PdfReader

MAX_PAGES = 60
MAX_BYTES = 8 * 1024 * 1024
MAX_CONTENT = 4 * 1024 * 1024
MAX_CHARS = 180_000
STOP = set('a an and are as at be been by can could did do does for from had has have how i if in into is it me my of on or our please should show tell that the their them there they this to up us use was were what when where which who why will with would you your need needs know much many long'.split())
WORDS = re.compile(r"[a-z0-9]+")
REFUSAL = "I couldn't find enough evidence in this document to answer that."


def tokens(text):
    words = []
    for w in WORDS.findall(text.lower()):
        if len(w) < 2 or w in STOP:
            continue
        if w.endswith('ies') and len(w) > 4:
            w = w[:-3] + 'y'
        elif w.endswith('s') and len(w) > 3 and not w.endswith(('ss', 'us', 'is')):
            w = w[:-1]
        words.append(w)
    return words


@dataclass(frozen=True)
class Passage:
    page: int
    text: str
    heading: str = ''


class Index:
    def __init__(self, pages, *, sample=False):
        self.page_count = len(pages)
        self.text_pages = sum(bool(p.strip()) for p in pages)
        passages = []
        for page_number, page in enumerate(pages, 1):
            # Prefer natural line breaks before a heading. Long paragraphs use a word window.
            text = page
            if sample:
                furniture = {'HANDBOOK DESK / SAMPLE SCHOOL HANDBOOK',
                             'Fictional example. Not an actual school policy.',
                             str(page_number)}
                text = '\n'.join(line for line in page.splitlines() if line.strip() not in furniture)
            lines = [line.strip() for line in text.splitlines() if line.strip()]
            heading, paragraph = [], []
            blocks = []
            for pos, line in enumerate(lines):
                short_label = pos < len(lines) - 1 and len(line.split()) <= 7 and not re.search(r'[.!?]$', line)
                starts_block = not paragraph or re.search(r'[.!?]$', paragraph[-1])
                if short_label and starts_block:
                    if paragraph:
                        blocks.append((' / '.join(heading), ' '.join(paragraph)))
                        heading, paragraph = [], []
                    heading.append(line)
                else:
                    paragraph.append(line)
            if paragraph or heading:
                blocks.append((' / '.join(heading), ' '.join(paragraph)))
            for context, part in blocks:
                words = (part or context).split()
                for start in range(0, len(words), 84):
                    if start and len(words) - start <= 21:
                        break
                    excerpt = ' '.join(words[start:start+105])
                    passages.append(Passage(page_number, excerpt, context if part else ''))
        self.passages = passages
        self.term_counts = [Counter(tokens(f'{p.heading} {p.text}')) for p in passages]
        self.lengths = [sum(t.values()) for t in self.term_counts]
        self.avg_length = (sum(self.lengths) / len(self.lengths)) if self.lengths else 1
        self.avg_length = self.avg_length or 1
        df = Counter(w for row in self.term_counts for w in row)
        n = len(passages)
        self.idf = {w: math.log1p((n - f + 0.5) / (f + 0.5)) for w, f in df.items()}

    def rank(self, question):
        query = set(tokens(question))
        if not query:
            return []
        ranked = []
        for p, counts, length in zip(self.passages, self.term_counts, self.lengths):
            overlap = query.intersection(counts)
            if not overlap:
                continue
            norm = 1.4 * (0.25 + 0.75 * length / self.avg_length)
            score = sum(self.idf[w] * 2.4 * counts[w] / (counts[w] + norm) for w in overlap)
            ranked.append((score, len(overlap) / len(query), p))
        return sorted(ranked, key=lambda r: (-r[0], -r[1], r[2].page))

    def answer(self, question):
        ranked = self.rank(question)
        terms = len(set(tokens(question)))
        if not ranked or ranked[0][1] < 0.40 or (terms > 1 and ranked[0][1] * terms < 1.99):
            return {'status': 'not_found', 'mode': 'extractive', 'answer': REFUSAL, 'sources': []}
        score, _, top = ranked[0]
        # Show one passage per page, with similar-score alternatives only.
        sources, pages = [], set()
        for s, coverage, p in ranked:
            if s < score * 0.89 or coverage < 0.40 or p.page in pages:
                continue
            sources.append({'page': p.page, 'text': p.text})
            pages.add(p.page)
            if len(sources) == 3:
                break
        return {'status': 'answered', 'mode': 'extractive', 'answer': top.text, 'sources': sources}


def read_pdf(data, *, sample=False):
    if not data.startswith(b'%PDF-'):
        raise ValueError('Select a valid PDF file.')
    try:
        pdf = PdfReader(BytesIO(data), strict=False)
        encrypted = pdf.is_encrypted
        count = 0 if encrypted else len(pdf.pages)
    except Exception as exc:
        raise ValueError('This PDF could not be opened. Try exporting it again.') from exc
    if encrypted:
        raise ValueError('Password-protected PDFs are not supported.')
    if count > MAX_PAGES:
        raise ValueError(f'Pick a PDF with {MAX_PAGES} pages or fewer.')
    pages, chars = [], 0
    for p in pdf.pages:
        try:
            contents = p.get_contents()
            if contents and len(contents.get_data()) > MAX_CONTENT:
                raise ValueError('A PDF page is too complex to index.')
            text = (p.extract_text() or '').strip()
        except ValueError:
            raise
        except Exception as exc:
            raise ValueError('The PDF contains a page that could not be read.') from exc
        chars += len(text)
        if chars > MAX_CHARS:
            raise ValueError('This PDF has too much text. Try a shorter copy.')
        pages.append(text)
    index = Index(pages, sample=sample)
    if not index.passages:
        raise ValueError('No selectable text found. Scanned PDFs need OCR first.')
    return index
