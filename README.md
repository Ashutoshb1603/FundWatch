# FundWatch

**Evidence-first mutual fund disclosure intelligence.** Upload two monthly factsheets for the same scheme; FundWatch extracts the numbers, compares them deterministically, flags material changes against configurable thresholds, links every finding back to a source page, and optionally uses Amazon Bedrock or Groq to explain the computed findings in plain language.

FundWatch answers **what changed, where, and by how much** — it never recommends buying, selling, or holding any security.

---

## Architecture

**Deterministic code does the math. LLMs only explain it.**

```text
Upload → Extract → Validate → Normalize → Compare → Detect Material Changes
       → Attach Evidence → Optional LLM Explanation → Analyst Brief & Chat
```

Every number, diff, and materiality flag is computed in plain Python (`backend/src/comparison.py` and `backend/src/materiality.py`) with no LLM in the calculation path. Amazon Bedrock (or Groq as a zero-AWS fallback) receives only the already-computed findings and generates narrative explanations (`backend/src/bedrock/`). When no LLM credentials are configured, every screen — findings table, movers chart, evidence drawer, and ranked analyst brief — still works from the deterministic layer alone.

### Repository Layout

```text
backend/
  src/
    schema.py              Normalized data model + Finding/Evidence schemas
    extraction/            pdfplumber (primary) + Amazon Textract (scanned-PDF fallback)
    normalization.py       Raw extraction → normalized FundSnapshot
    validation.py          Same-fund and comparable-period checks
    comparison.py          Deterministic diff engine (no LLM)
    materiality.py         Configurable thresholds → HIGH / MEDIUM / LOW priority
    bedrock/               Grounded prompts + Bedrock Converse / Groq client with fallback
    brief.py               Deterministic analyst brief + optional narrative
    pipeline.py            End-to-end orchestrator
    api.py                 FastAPI server for local dev and single-instance deployment
  lambda_handlers/         AWS Lambda wrappers (one per Step Functions state)
  tests/                   Deterministic pipeline and FastAPI endpoint tests

infra/
  template.yaml            AWS SAM template (S3, API Gateway, Lambda, Step Functions, DynamoDB)
  statemachine.asl.json    Step Functions workflow definition

frontend/                  Next.js 14 + Tailwind CSS UI
  app/                     Upload → processing → dashboard flow
  components/              Dashboard, FindingsTable, MoversChart, EvidenceDrawer,
                           AnalystBriefPanel, AnalystChat, UploadPanel, ProcessingView
  public/sample/           Bundled July & August 2026 HDFC factsheets for one-click demo
```

## Quick Start (Local, No AWS Required)

### 1. Backend

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # optional: add GROQ_API_KEY or AWS credentials
uvicorn src.api:app --reload --port 8000
```

- **Optional LLM without AWS:** Set `GROQ_API_KEY` in `backend/.env` (uses `GROQ_MODEL`, default `openai/gpt-oss-120b`; set `LLM_PROVIDER=bedrock|groq` to force a provider). Free-tier rate limits are handled with compacted findings and HTTP 429 retries.
- **API configuration:** Optionally set `CORS_ALLOW_ORIGINS` (comma-separated) and `MAX_STORED_SCANS` (default `50`) in `backend/.env`.

### 2. Frontend

```bash
cd frontend
npm ci
cp .env.local.example .env.local   # points at http://localhost:8000
npm run dev
```

Open **http://localhost:3000**, click **Use sample** (uses the bundled HDFC factsheets in `frontend/public/sample/`) or upload two PDF factsheets for the same scheme, and click **Analyze Changes**.

## Running Tests & Build

```bash
# Backend deterministic core + API tests (no AWS or PDFs required)
cd backend
pytest -v

# Frontend production build & type check
cd frontend
npm ci && npm run build
```

## AWS Deployment

Two deployment paths are included:

1. **App Runner + Amplify (fastest):** See [DEPLOY.md](DEPLOY.md) for deploying the FastAPI backend on AWS App Runner and the Next.js frontend on AWS Amplify.
2. **Serverless SAM stack:** Deploy `infra/template.yaml` (S3, API Gateway, Lambda, Step Functions, DynamoDB, Textract, Bedrock):
   ```bash
   cd infra
   sam build
   sam deploy --guided
   ```
   Point `NEXT_PUBLIC_API_BASE_URL` at the deployed API Gateway URL. For multi-scheme AMC factsheets, enter the scheme name in the UI to focus extraction on the relevant pages.

## License

[MIT](LICENSE)
