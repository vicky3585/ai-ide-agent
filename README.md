
# Web IDE Agent

A complete web-based IDE with integrated AI agent system that matches/exceeds Replit Agent capabilities. Features a LangGraph-powered multi-agent system with sandboxed code execution, vector memory, and human-in-the-loop approval.

## 🚀 Features

- **VS Code Web IDE**: Full-featured code editor accessible via browser at `/ide`
- **Multi-Agent AI System**: LangGraph orchestration with three specialized agents:
  - **Planner**: Breaks tasks into executable steps
  - **Coder**: Writes production-ready code
  - **Tester**: Validates code quality and correctness
- **Intelligent Model Routing**: LOCAL_FIRST policy tries vLLM (GPU), falls back to OpenAI
- **Vector Memory**: PostgreSQL with pgvector for context storage and retrieval
- **Secure Sandbox**: Docker-based execution with seccomp, resource limits, and restricted user
- **Web Preview**: Live preview of sandboxed applications at `/preview/*`
- **Human-in-Loop**: LangGraph checkpoints for approval of dangerous operations

## 📋 Prerequisites

- Ubuntu 24.04+ (or compatible Linux distribution)
- Docker and Docker Compose
- OpenAI API key (for AI capabilities)
- (Optional) NVIDIA GPU for local vLLM inference

## 🔧 Quick Start

1. **Clone and setup:**
   ```bash
   cd /home/ubuntu/web-ide-agent
   cp .env.example .env
   # Edit .env and add your OPENAI_API_KEY
   ```

2. **Start all services:**
   ```bash
   docker compose up -d
   ```

3. **Access the system:**
   - Web UI: http://localhost:8080
   - IDE: http://localhost:8080/ide (password: admin or your IDE_PASSWORD)
   - API: http://localhost:8080/api/healthz

## 🏗️ Architecture

```
┌─────────────┐
│   Nginx     │  Reverse Proxy
│   :8080     │  Routes /ide, /api, /preview
└──────┬──────┘
       │
   ┌───┴────────────────────────┐
   │                            │
┌──▼───────┐         ┌─────────▼──────┐
│ Web UI   │         │  code-server   │
│ React    │         │  VS Code Web   │
└──┬───────┘         └────────────────┘
   │
┌──▼──────────┐
│  API        │  FastAPI + JWT Auth
│  :8000      │  User/Org Management
└──┬──────────┘
   │
┌──▼──────────────┐
│  Agent Service  │  LangGraph Workflow
│  :8001          │  Planner → Coder → Tester
└──┬──────────────┘
   │
   ├──► PostgreSQL+pgvector (Memory Store)
   ├──► Redis (Cache/Queue)
   ├──► vLLM (Local GPU, optional)
   ├──► OpenAI API (Fallback/Primary)
   └──► Sandbox (Secure Execution)
```

## 🧪 Testing the Agent

```bash
# Register user
curl -X POST http://localhost:8080/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","username":"test","password":"test123"}'

# Login
curl -X POST http://localhost:8080/api/auth/login \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=test&password=test123"

# Run agent task (use token from login)
curl -X POST http://localhost:8080/api/agent/run \
  -H "Authorization: Bearer <your-token>" \
  -H "Content-Type: application/json" \
  -d '{"task":"Create a Python hello world script"}'
```

## 📚 Documentation

- [ARCHITECTURE.md](ARCHITECTURE.md) - System architecture and design
- [RUNBOOK.md](RUNBOOK.md) - Operational procedures and troubleshooting
- [CHECKLIST.md](CHECKLIST.md) - Implementation checklist
- [contracts/](contracts/) - API specifications and schemas

## 🔒 Security Features

- JWT-based authentication
- Sandboxed code execution with:
  - Restricted user (non-root)
  - Seccomp filtering
  - Resource limits (CPU, memory)
  - Network isolation
- Human approval for dangerous operations (shell_run)

## 📦 Services

| Service | Port | Description |
|---------|------|-------------|
| nginx | 8080 | Reverse proxy and main entry point |
| web | 3000 | React frontend |
| api | 8000 | FastAPI backend |
| agent | 8001 | LangGraph agent service |
| code-server | 8443 | VS Code web IDE |
| postgres | 5432 | PostgreSQL with pgvector |
| redis | 6379 | Redis cache |
| sandbox | - | Execution sandbox |

## 🛠️ Development

See [RUNBOOK.md](RUNBOOK.md) for detailed setup, development, and troubleshooting instructions.

## 📄 License

MIT License - See LICENSE file for details
