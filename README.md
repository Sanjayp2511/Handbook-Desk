# Handbook Desk

**Ask the handbook. See the source.**

School handbooks have answers to routine questions, but a parent looking up a fee deadline or a teacher checking the leave rules may not know what to search for. Handbook Desk lets them ask a question in plain English and check the original wording on the cited PDF page.

The included five-page handbook is fictional. It contains no student records or actual school policies.

![Handbook Desk showing a term fee deadline with its page 3 citation](docs/demo-desktop.png)

## Run it locally

> No API token, model download, database, or paid service is needed for the default demo. Use Python 3.10 or newer.

1. Extract the ZIP and open a terminal in the `handbook-desk` folder.
2. Create and activate a virtual environment.

   macOS/Linux:
   ```sh
   python3 -m venv .venv
   source .venv/bin/activate
   ```

   Windows PowerShell:
   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

3. Install dependencies and start the server:
   ```sh
   python -m pip install -r requirements.txt
   python -m uvicorn app:app
   ```
4. Open **http://127.0.0.1:8000**. Click **When are term fees due?** and open its **Open page 3** citation. Then ask **What's today's lunch menu?** to see an abstention. The other example questions cover uniform (page 2) and planned leave (page 4). Try a separate, non-sensitive text PDF with **Upload a PDF**.

## Data and approach

| Stage | What it does |
| --- | --- |
| Extract | `pypdf` reads the text of each page separately and keeps its 1-based page number. |
| Chunk | Groups short headings and their text into passages. Long passages use overlapping word windows. The sample has 5 pages and 15 passages. |
| Retrieve | A sparse BM25-style scorer ranks passages. Its term statistics reward rare matching terms and normalize for passage length. |
| Answer | The default returns the top matching source text, or abstains if query-term coverage is low. It does not call an LLM. |
| Cite | The app shows the source passage and opens the cited PDF page in viewers that support PDF page fragments. |
| Generate (optional) | A local Ollama model can summarize retrieved evidence. The API checks that cited pages came from retrieval; it does not verify every claim. |

**Why this baseline?** It is fast, explainable and cheap to run. Keeping the page number on each passage makes citations traceable. It can miss paraphrases, and matching a few relevant words does not prove the PDF answers the question. An embedding or hybrid retriever is an appropriate next experiment, not a feature of this version.

## Evaluation and what failed

Run `python evaluate.py` and `python -m unittest discover -s tests -v`.

| Metric | Result |
| --- | --- |
| Raw retrieval Hit@1 | 12/12 answerable questions had the correct top-ranked page |
| Raw retrieval Hit@3 | 12/12 had the correct page among the first three distinct pages |
| Correct first citation and expected answer phrase | 12/12 answerable questions |
| Abstention on unsupported questions | 4/5 |
| API checks | 6 passed, including PDF lifecycle and mocked local-model citation validation/fallback |

This is a 17-question, hand-written **demo set on the same fictional PDF** used to design the app. It is not a held-out benchmark or a measure of real-world reliability. The missed abstention asks about a **penalty for late term fees**. The retriever finds the fee deadline, but the passage says nothing about a penalty. A citation makes that error checkable; it does not make the answer correct. Compare sparse and hybrid retrieval using more PDFs and a held-out test set, and measure false answers separately on unsupported questions that share wording with the docs.

## Business impact to test

The goal is to help families and teachers find school policies faster and cut repeated questions to the front office. No time savings or adoption were measured. To test impact, give participants comparable lookup tasks using their usual PDF search and using Handbook Desk. Rotate which tool comes first. Compare time to a **verified** answer, correctness, and how often they still need to ask the front office.

## Optional local generation

If you have Ollama running at `127.0.0.1:11434`, choose a model you already have installed (`ollama list`). Set `OLLAMA_MODEL` to that exact model name, restart the app and check **Summarize with local AI**. `export OLLAMA_MODEL=your-installed-model` on macOS/Linux; `$env:OLLAMA_MODEL = "your-installed-model"` on PowerShell.

Only the question and retrieved snippets go to the loopback Ollama endpoint. A missing model, invalid response or citation outside the supplied pages falls back to the extractive answer. The API path was tested with mocked Ollama responses; no live model was needed for the verified demo. Compare generated claims with source passages before relying on them.

## Deployment and boundaries

- **Local use:** Upload is on by default. Limits are 8 MB and 60 pages. Scans need OCR first. Encrypted PDFs are rejected. Uploaded source bytes are not intentionally written to disk; extracted text is held in a bounded in-memory cache (16 PDFs), inaccessible after 30 minutes, on reset, eviction, or server restart. Use only non-sensitive documents. This is not a production privacy or retention guarantee.
- **Recruiter demo:** `Dockerfile` and `render.yaml` are included. Both default to **sample only** and run without a model. To host on Render, put this folder in your own repo, set up a Blueprint pointing at it, review the service settings and verify `/healthz`, the sample question, and the citation link after deploy. This package has not been published to a public URL. Do not enable anonymous uploads on a public host without adding authentication, rate/compute limits and isolated PDF processing.
- **Docker locally:** from the project folder, run `docker build -t handbook-desk .` then `docker run --rm -p 127.0.0.1:8000:8000 handbook-desk`. The container config is included but was not run in this build; the live browser checks used the Python setup above.

## Files

- `app.py`, `rag.py`: FastAPI routes, PDF indexing and answer logic.
- `static/`: Responsive browser UI; no frontend build step.
- `data/`: Fictional sample PDF, its source generator (requires ReportLab), and labelled eval questions.
- `evaluate.py`, `tests/`: Evaluation and API tests.
- [DEMO.md](DEMO.md): 60-second walkthrough and two interview talking points.
