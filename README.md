# 🤖 Agentic Incident Triage System

An **event-driven, AI-powered incident triage system** that automatically analyzes monitoring alerts, makes structured triage decisions using GPT-4.1, and executes remediation actions through a policy-driven workflow engine.

## 🏗️ Architecture

```
📨 Monitoring Alerts
       ↓
☁️ Azure Event Hub (async, AMQP over WebSocket)
       ↓
📥 Event Consumer (idempotency + checkpointing)
       ↓
🤖 Agent Service (GPT-4.1) ──→ 🔧 Tools Service
   (analyzes, reasons, decides)    (runbooks, logs, deployments)
       ↓
⚙️ Workflow Service
   ├── ✅ Safe actions → auto-execute (ticket, notify)
   ├── ⏳ Risky actions → approval queue (rollback, restart)
   └── 📋 Audit trail
       ↓
💾 Results + 📊 Traces + 📈 Metrics
```

## 🧩 Services

| Service | Port | Responsibility |
|---------|------|---------------|
| **Tools Service** | 8001 | Context APIs (runbooks, deployments, logs) + Dashboard |
| **Agent Service** | 8000 | GPT-4.1 triage decision-making |
| **Workflow Service** | 8002 | Policy engine + action execution + approval queue |
| **Event Consumer** | — | Reads Event Hub → orchestrates Agent → Workflow |
| **Producer** | — | Publishes incident events to Event Hub |

## 🔑 Key Patterns

- **"AI Decides → Workflow Executes"** — Agent never executes actions directly
- **Event-driven architecture** — Azure Event Hub with AMQP over WebSocket
- **Policy engine** — Safe actions auto-execute, risky actions require approval
- **Human-in-the-loop** — Approval queue for high-risk actions
- **Structured AI output** — JSON schema + Pydantic validation
- **Idempotency** — Duplicate events are detected and skipped
- **Correlation ID tracing** — End-to-end observability
- **OpenTelemetry traces** — Span-level visibility across all services
- **AI evaluation** — Golden dataset with 90% accuracy, quality gate in CI

## 🛠️ Tech Stack

- **AI:** Azure OpenAI GPT-4.1
- **Eventing:** Azure Event Hub (AMQP over WebSocket)
- **API:** Python / FastAPI
- **Validation:** Pydantic
- **Observability:** OpenTelemetry + custom metrics
- **Testing:** pytest (22 tests) + AI evaluation (10 golden cases)
- **CI/CD:** GitHub Actions (lint → test → eval)
- **Linting:** Ruff

## 📊 Quality Metrics

| Metric | Score |
|--------|-------|
| Unit Tests | 22/22 ✅ |
| Lint (ruff) | All passed ✅ |
| AI Evaluation (GPT-4.1) | 90% accuracy ✅ |
| Quality Gate | ≥ 80% ✅ |

## 🚀 Quick Start

### Prerequisites
- Python 3.11+
- Azure OpenAI resource with GPT-4.1 deployed
- Azure Event Hub namespace

### Setup

```bash
# Clone
git clone https://github.com/sanjay659/agentic-incident-triage.git
cd agentic-incident-triage

# Install dependencies
pip install fastapi uvicorn httpx pydantic openai python-dotenv azure-eventhub
pip install opentelemetry-api opentelemetry-sdk
pip install pytest ruff

# Configure
cp .env.example .env
# Edit .env with your Azure OpenAI and Event Hub credentials
```

### Run locally

```bash
# Terminal 1: Tools Service
cd services/tools-service
uvicorn tools_service.main:app --port 8001

# Terminal 2: Agent Service
cd services/agent-service
uvicorn agent_service.main:app --port 8000

# Terminal 3: Workflow Service
cd services/workflow-service
uvicorn workflow_service.main:app --port 8002

# Terminal 4: Event Consumer
cd services/event-consumer
python -m event_consumer.main

# Terminal 5: Send test events
cd services/ingestor
python -m ingestor.producer
```

### Run tests

```bash
# Lint
ruff check .

# Unit tests
pytest tests/ -v

# AI evaluation (mock - free)
python eval/run_eval.py --verbose

# AI evaluation (live GPT-4.1)
python eval/run_eval.py --live --verbose
```

## 📂 Project Structure

```
agentic-incident-triage/
├── libs/shared/              # Reusable models, config, tracing, metrics
├── services/
│   ├── agent-service/        # GPT-4.1 triage agent
│   ├── tools-service/        # Context APIs + dashboard
│   ├── workflow-service/     # Policy engine + action execution
│   ├── event-consumer/       # Event Hub listener
│   └── ingestor/             # Event producer
├── eval/                     # Golden dataset + evaluation script
├── tests/                    # Unit tests (22 tests)
├── prompts/                  # Version-controlled AI prompts
└── .github/workflows/        # CI pipeline
```

## 📄 License

MIT