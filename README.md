# AgriAssist-TN — Hybrid RAG Agriculture Assistant

A chatbot that answers Tamil Nadu farmers' questions (in Tamil or English) about
real government agriculture schemes — subsidies, eligibility, how to apply — by
searching actual scraped scheme data and using GPT to write the answer. It
doesn't make things up: every answer is grounded in real scheme text pulled
from `tn.gov.in`.

## How it works (the flow)

1. **Get the data.** A scraper pulls scheme details from the Tamil Nadu
   government's Agriculture department page and saves them as JSON.
2. **Chunk it.** Each scheme is split into labeled pieces — overview,
   eligibility, benefits, how to apply — instead of one big blob of text.
3. **Embed + index.** Every chunk is turned into a vector (OpenAI embeddings)
   and stored in a FAISS index, so it can be searched by *meaning*, not just
   exact words.
4. **A farmer asks a question.** The app detects the language, rewrites vague
   follow-ups ("which one pays more?") into a full question using
   conversation history, and pulls out any farmer details mentioned
   (district, crop, land size).
5. **Hybrid search.** The question is searched two ways at once — FAISS
   (meaning-based) and BM25 (keyword-based) — and the two ranked lists are
   merged with Reciprocal Rank Fusion, so a chunk that's strong in either
   search still surfaces.
6. **Rerank.** A cross-encoder model re-checks the top candidates by reading
   the question and each chunk *together*, for a more accurate final order.
7. **Eligibility filter.** Chunks for schemes the farmer clearly doesn't
   qualify for (wrong district, wrong crop) get dropped before they ever
   reach GPT.
8. **Answer + translate.** GPT writes the answer from the surviving chunks.
   If the farmer asked in Tamil, the answer is translated back to Tamil.
9. **Show it.** The Streamlit UI displays the answer and matching schemes,
   and keeps the conversation + farmer profile in memory for the next
   question.

## Project structure

```
backend/
  config.py                  settings loader (.env)
  ingestion/scraper.py        pulls scheme data from tn.gov.in
  processing/                 splits scheme JSON into chunks
  embeddings/embedder.py      OpenAI embedding wrapper
  vectorstore/                FAISS index build + load/search
  retrieval/                  BM25 index + hybrid fusion (RRF)
  reranker/                   cross-encoder reranker
  rag/                        language detection, query rewriting, memory,
                               translation, answer generation, and
                               pipeline.py (the orchestrator that ties it
                               all together)
  eligibility/checker.py      eligibility gating
frontend/
  app.py                       Streamlit entry point
  components/                  UI pieces (search box, scheme cards, sidebar...)
  services/backend_bridge.py   connects the UI to the RAG pipeline
  state/session.py             session state helpers
data/
  raw/         scraped scheme JSON
  processed/   chunked text (chunks.jsonl)
  vectorstore/ FAISS index + metadata
```

## 1. Prerequisites

- Python 3.10+
- An OpenAI API key (for embeddings + GPT answers) — get one at platform.openai.com

## 2. Set up the environment

```bash
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # Mac/Linux

pip install -r requirements.txt
```

## 3. Add your API key

Copy `.env.example` to `.env`:

```bash
copy .env.example .env         # Windows
# cp .env.example .env         # Mac/Linux
```

Open `.env` and fill in:

```
OPENAI_API_KEY=your-key-here
```

The `LANGCHAIN_*` keys are optional. Leave `LANGCHAIN_TRACING_V2` unset (or
`false`) and the app runs exactly the same. Set it to `true` with a real
`LANGCHAIN_API_KEY` and every query/answer/translation LLM call, every
embedding call, and the retrieval + eligibility-filter steps are traced
live to your LangSmith project (`LANGCHAIN_PROJECT`) as one run tree per
question — useful for debugging bad answers and for building an
evaluation dashboard later.

## 4. Build the data (one time)

Run these in order — each one reads the previous step's output.

```bash
python -m backend.ingestion.scraper
```
Scrapes scheme data from tn.gov.in → `data/raw/tn_agri_schemes.json`

```bash
python -m backend.processing.run_chunking
```
Splits each scheme into chunks → `data/processed/chunks.jsonl`

```bash
python -m backend.vectorstore.build_index
```
Embeds every chunk and builds the FAISS index → `data/vectorstore/`

This last step calls the OpenAI API — it needs internet access and costs a
small amount. You only need to redo it if the underlying scheme data changes.

## 5. Run the app

```bash
streamlit run frontend/app.py
```

Opens in your browser. Ask a question in Tamil or English to try it.

## Try the backend without the UI (optional)

```bash
python -m backend.rag.run_pipeline
```

Runs two sample questions straight through the pipeline and prints the
rewritten query, extracted farmer profile, and answer — a quick way to check
the backend works before touching the UI.

## Notes

- `requirements.txt` installs everything needed to run the app end to end.
- Want the full build-it-yourself walkthrough — why each piece exists, code

