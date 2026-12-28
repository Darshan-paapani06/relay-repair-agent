# Relay · repair visit dispatch

A simulated bilingual call desk for ten home visits, three technicians and four waiting customers. Each run shows what the customer said, which LangGraph nodes ran, and why the schedule changed or stayed put. Only fictional customers are used.

[Three-minute narrated demo](Relay-demo.mp4) · [Integration design](integration.md) · [Test results](results.json) · [10 JSONL examples](training.jsonl) · [Walkthrough](review.md)

## Run locally

Use Python 3.12 and Docker Compose. From the repository root, create a virtual environment, activate it and run the following commands.

```sh
python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
# macOS/Linux instead: source .venv/bin/activate
python -m pip install -r requirements.txt
docker compose up -d
docker compose ps
```

Copy `.env.example` to `.env`. Wait until both databases accept connections. For a quick deterministic replay, set `MODEL=rules`. For model-assisted extraction use a local Ollama server with `ollama pull qwen3-vl:2b` and keep the example model settings. Another OpenAI-compatible endpoint can be selected with MODEL_URL, MODEL and MODEL_KEY. Use only mock data. Local model inference may be slow on CPU.

```sh
python cases.py
# With Ollama running, verify Hindi and English with no fallback
python live_check.py
python app.py
```

Open [localhost:5088](http://127.0.0.1:5088). In a second activated terminal run `python verify_db.py` after a call. The application seeds an empty database once for tomorrow in India. Use a fresh demo database for a different day. The supplied local passwords and single-threaded development server are only for a private demo.

## Replay

Choose Asha and confirm the sample. Request 11 am, which is full. Next choose Ravi and the Hindi reschedule. Watch the waiting customer take his old slot. Cancel Neha's visit. Compare the inspection fee with an unknown repair quote. Try a hazard and an opt-out. Human review and Database show persisted evidence.

The keypad and text box represent one call turn. Read aloud uses browser speech synthesis. There is no phone provider, live retry worker or automated human resolution. The demo video uses narrated snapshots from the running app, deterministic rules and embedded PostgreSQL (PGlite) with MongoDB. The normal Compose setup uses PostgreSQL 16 and MongoDB 7. The video demonstrates the fallback path, not model accuracy.

## Agent flow

```mermaid
flowchart TD
    A[Simulated call] --> B[Calling agent]
    B -->|1 or 3| C[Detail agent]
    B -->|Cancel, invalid, missed or blocked| D[Decision agent]
    C -->|Question| R[Retrieve FAQ and verify quote]
    R --> D
    C -->|Details or safety flag| D
    D -->|Unclear, full or urgent| H[Human queue]
    D -->|Other outcome| S[Commit schedule and response]
    H --> S
    S --> M[Deliver transcript to MongoDB]
```

- **State** carries mock visits, key, reply, extracted fields, path and outcome. Safety and opt-out checks take precedence over normal scheduling. Human review is a persisted handoff, not a blocking graph interrupt.
- **LangChain** uses a bilingual prompt and a Pydantic output parser. The local Ollama path constrains generation to the JSON schema through a LangChain runnable. Other compatible endpoints use ChatOpenAI. Explicit time markers such as शाम and pm are checked against the original text. Model failures fall back to a limited comma-separated parser. Try `AC leaking, City Mall, 9 am`. Use STRICT_MODEL=1 to surface provider errors. Unsupported or incomplete details trigger review. Small models can misinterpret unrestricted replies.
- **Retrieval** scores lexical overlap with required intent words in [faq.json](faq.json). In model mode the retrieved passage grounds a LangChain answer. Only an exact match is accepted, otherwise the original quote is used. Rules mode directly returns the passage. A missing match goes to a person. This small index can miss paraphrases.
- **Scheduling** assumes all technicians can repair all appliances, each slot is one job, and waiting customers accept any opening. Keep the original slot when a request conflicts. Use FIFO for cancellations and released reschedule slots. A transaction lock serializes this small demo. At scale, extract first and lock only the affected team and day with a revision check.

## Persistence and evidence

[PostgreSQL schema](schema.sql) keeps relational facts and uniqueness constraints together. The primary key on day, technician and hour prevents double booking. The visit ID is unique too. [Schedule query](schedule.sql) lists tomorrow's visits by technician. The response row doubles as an outbox. Its temporary JSON payload is cleared after successful delivery.

MongoDB stores varied customer replies, JSON details, graph paths and handoff reasons in relay_demo.calls. The run UUID is the document ID, so retrying a delivery replaces the same record. Reloading the dashboard retries pending documents.

```javascript
db.getSiblingDB("relay_demo").calls.find({human: true})
```

[Tests](cases.py) exercise the real graph on fresh in-memory fixtures with deterministic parsing. They check all eight assigned cases, four additional outcomes, routing, opt-out suppression, FIFO promotion and slot uniqueness. The [database check](verify_db.py) separately challenges the primary key and reads actual handoffs.

## LangSmith

[Successful confirmation](https://aws.smith.langchain.com/public/fa9a0c88-3cb9-4d5c-a1fa-67b99af6d496/r) · [Controlled model outage](https://aws.smith.langchain.com/public/a6503959-8d78-44ed-9487-8c3db4bcf667/r)


Set LANGSMITH_API_KEY locally, then run `python traces.py`. The first fixture runs a confirmation. The second intentionally points extraction to a closed local port with strict errors so that LangSmith records a failed graph run. Open the relay-repair project and share the two mock runs after reviewing their contents. Hosted trace links require a configured account. Never commit .env.

### Live smoke test

On 28 December 2026, the local Qwen3-VL 2B model completed both graph runs with fallback disabled. The English AC complaint was confirmed at 09:00. The Hindi refrigerator request was rescheduled to 16:00. These are two integration checks, not an accuracy benchmark. The application validates explicit times and routine symptom descriptions after generation. An explicit hazard bypasses the model and goes to the human queue.

### Local execution records

[Confirmed visit](local-success.json) and [controlled model outage](local-error.json) are local LangGraph event logs. Run `python offline_runs.py` to reproduce both. These files are separate from hosted LangSmith traces.
