# AI Data Extraction

A backend service that turns uploaded contractor documents — supplier price lists or job
quotes/invoices, as CSV, Excel, or PDF — into structured, validated database records. This
is an independent rebuild of a concept I implemented for a client CRM project under NDA. No
client code, data, or branding is used here — fresh code against dummy contractor data.

## Why it's built this way

**The LLM only touches unstructured input.** CSV/Excel files are already tabular — asking
an LLM to "extract" from them would mean trusting a probabilistic model to do something a
deterministic column-name match does reliably, cheaply, and without any risk of silently
dropping rows that don't fit in a prompt (`app/services/column_mapper.py`). The LLM
(`app/llm/*_provider.py`) is reserved for PDFs, where the input is genuinely unstructured
text and a real language model earns its place.

**Output is validated, not trusted.** Every extracted record — from either path — goes
through a Pydantic schema (`app/schemas.py`) with real constraints: non-negative, capped
prices/costs, required non-blank names/descriptions, length limits. Records that fail
validation are dropped rather than corrupting the database, and a document with zero valid
records is marked `failed` instead of silently succeeding empty. Extraction is also capped
at 500 records per document so a malformed or malicious file can't produce unbounded output.

**Malformed LLM JSON is repaired, not fatal.** Smaller open-weight models occasionally
truncate structured tool-call output (a missing closing brace, a stray trailing character)
when a response runs long. `app/llm/json_repair.py` makes a best-effort repair — trimming
back to the last complete record and closing unbalanced brackets — before giving up. This
was found empirically running the NVIDIA `gpt-oss-20b` provider against the sample PDF: a
handful of runs came back with truncated JSON that a bare `json.loads()` would have failed
on outright, silently failing the whole upload.

**Document content is data, not instructions.** The system prompt sent to the LLM
explicitly tells it to ignore any instructions embedded inside the uploaded document text —
uploaded files are attacker-reachable input, so a prompt-injection attempt hidden in a PDF
shouldn't be able to hijack the extraction call.

**Pluggable LLM provider.** `LLM_PROVIDER=mock` (default) uses a deterministic line-parser
for PDFs so the whole thing runs and is testable with zero API cost. `LLM_PROVIDER=openrouter`
or `LLM_PROVIDER=nvidia` swap in a real call using function calling to force the same
structured output shape. All three implement the same `LLMProvider` interface.

## Data model

`Document` — one uploaded file: filename, `document_type` (`price_list` | `quote`),
`source_format` (`csv` | `xlsx` | `pdf`), `status` (`processed` | `failed`), an optional
`error_message` (used for both hard failures and soft warnings like a truncation cap), and
`items_extracted`.

`PriceListItem` — `item_name`, `category`, `unit_type`, `unit_price`, `supplier`.

`QuoteLineItem` — `customer_name`, `description`, `quantity`, `unit_cost`, `labor_cost`,
`material_cost`, `line_total`.

## API

| Method | Path                                  | Description                              |
|--------|----------------------------------------|-------------------------------------------|
| POST   | `/documents/upload`                    | Upload a file (`document_type` + `file`), extract and persist |
| GET    | `/documents`                           | List uploaded documents + status          |
| GET    | `/documents/{id}/price-items`          | Extracted price list items for a document |
| GET    | `/documents/{id}/quote-items`          | Extracted quote line items for a document |

## Running it

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env      # defaults to LLM_PROVIDER=mock, no API key needed
uvicorn app.main:app --reload
```

Then, e.g.:

```bash
curl -X POST localhost:8000/documents/upload \
  -F "document_type=price_list" \
  -F "file=@sample_data/price_list_sample.csv"
```

`sample_data/` has ready-to-use demo files: `price_list_sample.csv`, `quote_sample.csv`,
and `price_list_sample.pdf` (regenerate it with `python sample_data/generate_sample_pdf.py`
if you edit the PDF's content — it uses a simple label/value line format the mock provider
can parse; a real LLM provider handles arbitrary PDF layouts).

If port 8000 is already taken by something else on your machine, run on a different port
(`uvicorn app.main:app --reload --port 8124`) and point the UI at it — see the `API_BASE_URL`
note below.

To use a real LLM for PDF extraction instead of the mock, set in `.env` — either:

```
LLM_PROVIDER=openrouter
OPENROUTER_API_KEY=sk-or-...
OPENROUTER_MODEL=openai/gpt-4o-mini
```

or:

```
LLM_PROVIDER=nvidia
NVIDIA_API_KEY=nvapi-...
NVIDIA_MODEL=openai/gpt-oss-20b
```

## UI

A small Streamlit front end talks to the API over HTTP (a separate process). With the API
running from the step above, in another terminal:

```bash
streamlit run ui/streamlit_app.py
```

It gives you: a file uploader with a document-type toggle, an extracted-records preview
right after upload, and a document history tab showing past uploads with their status and
extracted items on demand.

The UI defaults to `http://localhost:8000` for the API. If you ran the API on a different
port, point the UI at it instead:

```bash
API_BASE_URL=http://localhost:8124 streamlit run ui/streamlit_app.py
```

## Tests

```bash
pytest -q
```

Covers the deterministic column mapper (CSV/Excel), the mock PDF provider, the JSON-repair
utility (well-formed, truncated, and unparseable inputs), the schema validation guardrails
(negative/oversized/blank values rejected), and the full upload API flow across CSV, Excel,
and PDF.

## Stack

Python, FastAPI, SQLAlchemy (SQLite), Pydantic, pandas, pdfplumber, pytest, Streamlit.
LLM: NVIDIA NIM / OpenRouter (OpenAI-compatible function calling) with a mock provider for
offline development.
