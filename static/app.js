'use strict';
const el = (id) => document.getElementById(id);
const upload = el('upload'), ask = el('ask'), query = el('query');
let settings, current, pdfUrl = '/sample.pdf', objectUrl, revision = 0, asking = false;

function node(tag, className, text) {
  const n = document.createElement(tag);
  if (className) n.className = className;
  if (text) n.textContent = text;
  return n;
}
async function json(url, options) {
  const response = await fetch(url, options);
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(typeof data.detail === 'string' ? data.detail : 'Request failed. Please try again.');
  return data;
}
function empty(message) {
  const wrap = node('div', 'empty');
  const icon = node('div', 'empty-icon', '⌕');
  icon.setAttribute('aria-hidden', 'true');
  const copy = node('div');
  copy.append(node('strong', '', 'Your answer will appear here'), node('p', '', message));
  wrap.append(icon, copy);
  el('result').replaceChildren(wrap);
}
function select(doc, file) {
  const old = current;
  revision += 1;
  asking = false;
  if (objectUrl) URL.revokeObjectURL(objectUrl);
  objectUrl = file ? URL.createObjectURL(file) : undefined;
  pdfUrl = objectUrl || '/sample.pdf';
  current = doc;
  el('file-name').textContent = doc.name;
  el('file-meta').textContent = `${doc.pages} ${doc.pages === 1 ? 'page' : 'pages'} · ${doc.passages} indexed passages`;
  el('open-pdf').href = pdfUrl;
  el('examples').hidden = Boolean(file);
  el('reset').hidden = !file;
  query.value = '';
  ask.disabled = false;
  ask.firstChild.textContent = 'Ask ';
  empty(file ? 'Ask a question about the PDF you uploaded.' : 'Ask about the handbook to see an answer and its page citation.');
  if (old && old.id !== 'sample' && old.id !== doc.id) {
    fetch(`/api/documents/${old.id}`, {method: 'DELETE'}).catch(() => {});
  }
}
function showResult(data) {
  const label = node('div', 'answer-label', data.status === 'not_found' ? 'NOT ENOUGH EVIDENCE' : (data.mode === 'generated' ? 'AI SUMMARY' : 'ANSWER FROM SOURCE'));
  label.append(node('small', '', `${data.latency_ms} ms · server`));
  const result = el('result');
  result.replaceChildren(label, node('p', 'answer-text', data.answer));
  if (data.note) result.append(node('p', 'note', data.note));
  if (data.mode === 'generated') result.append(node('p', 'note', 'AI can misread a passage. Check the source before relying on this summary.'));
  data.sources.forEach((item, i) => {
    const details = node('details', 'evidence');
    details.open = i === 0;
    const sourceLink = node('a', '', `Open page ${item.page} ↗`);
    sourceLink.href = `${pdfUrl}#page=${item.page}`;
    sourceLink.target = '_blank';
    sourceLink.rel = 'noopener';
    details.append(node('summary', '', `Page ${item.page} · Source passage`), node('p', '', item.text), sourceLink);
    result.append(details);
  });
}
el('question-form').addEventListener('submit', async (event) => {
  event.preventDefault();
  if (!current || asking) return;
  const question = query.value.trim();
  if (question.length < 2) {
    el('result').replaceChildren(node('p', 'error', 'Enter a question first.'));
    query.focus();
    return;
  }
  const active = revision;
  asking = true;
  ask.disabled = true;
  ask.firstChild.textContent = 'Searching… ';
  el('result').replaceChildren(node('p', 'note', 'Looking for evidence in this PDF…'));
  try {
    const data = await json('/api/ask', {
      method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({document_id: current.id, question, generate: el('generate').checked}),
    });
    if (active === revision) showResult(data);
  } catch (error) {
    if (active === revision) el('result').replaceChildren(node('p', 'error', error.message));
  } finally {
    if (active === revision) {
      asking = false;
      ask.disabled = false;
      ask.firstChild.textContent = 'Ask ';
    }
  }
});
query.addEventListener('keydown', (event) => {
  if (event.key === 'Enter' && !event.shiftKey && !event.isComposing) {
    event.preventDefault();
    el('question-form').requestSubmit();
  }
});
for (const example of document.querySelectorAll('.example')) {
  example.addEventListener('click', () => {
    if (!current || asking) return;
    query.value = example.textContent;
    el('question-form').requestSubmit();
  });
}
function uploadError(text = '') {
  const message = el('upload-error');
  message.textContent = text;
  message.hidden = !text;
}
upload.addEventListener('click', () => el('file-picker').click());
el('file-picker').addEventListener('change', async (event) => {
  const file = event.target.files[0];
  event.target.value = '';
  if (!file) return;
  uploadError();
  if (!/\.pdf$/i.test(file.name)) return uploadError('Select a PDF file.');
  if (file.size > settings.max_bytes) return uploadError('Pick a PDF under 8 MB.');
  upload.disabled = true;
  el('reset').disabled = true;
  upload.textContent = 'Indexing PDF…';
  try {
    const name = Array.from(new TextEncoder().encode(file.name), b => b.toString(16).padStart(2, '0')).join('');
    const doc = await json('/api/documents', {method: 'POST', headers: {'Content-Type': 'application/pdf', 'X-Filename-Hex': name}, body: file});
    select(doc, file);
    query.focus();
  } catch (error) {
    uploadError(error.message);
  } finally {
    upload.disabled = false;
    el('reset').disabled = false;
    upload.textContent = '↑ Upload a PDF';
  }
});
el('reset').addEventListener('click', () => {
  uploadError();
  select(settings.sample);
  query.focus();
});
json('/api/config').then((data) => {
  settings = data;
  select(data.sample);
  upload.disabled = !data.uploads;
  el('mode-wrap').hidden = !data.generation;
  if (!data.uploads) el('upload-hint').textContent = 'This demo uses the fictional handbook. Run locally to try your own PDF.';
}).catch(() => {
  el('file-meta').textContent = 'Cannot reach server';
  uploadError('Refresh the page after starting the app.');
});
