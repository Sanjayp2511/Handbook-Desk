"""Small, transparent demo evaluation. Run from any directory."""
import json
from pathlib import Path
from statistics import median
from time import perf_counter
from rag import read_pdf

root = Path(__file__).resolve().parent / 'data'
index = read_pdf((root / 'Sample School Handbook.pdf').read_bytes(), sample=True)
cases = json.loads((root / 'eval.json').read_text(encoding='utf-8'))
top1 = top3 = correct = refusal = positive = negative = 0
elapsed = []
for row in cases:
    q, expected = row['question'], row['page']
    t = perf_counter()
    answer = index.answer(q)
    elapsed.append((perf_counter() - t) * 1000)
    rank = list(dict.fromkeys(p.page for _, _, p in index.rank(q)))
    citations = [s['page'] for s in answer['sources']]
    if expected is None:
        negative += 1
        ok = answer['status'] == 'not_found'
        refusal += ok
    else:
        positive += 1
        top1 += rank[:1] == [expected]
        top3 += expected in rank[:3]
        ok = citations[:1] == [expected] and row['contains'].lower() in answer['answer'].lower()
        correct += ok
    print(f"{'OK' if ok else 'MISS':4}  {q}  [expected: {expected}, cited: {citations}]")
print(f'Raw retrieval page Hit@1: {top1}/{positive}')
print(f'Raw retrieval page Hit@3: {top3}/{positive}')
print(f'Expected phrase + correct first page: {correct}/{positive}')
print(f'Abstention on unsupported questions: {refusal}/{negative}')
print(f'Median local extractive inference (no HTTP/UI): {median(elapsed):.3f} ms')
