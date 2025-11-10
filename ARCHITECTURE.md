
# Architecture Documentation

## System Overview

Web IDE Agent is a cloud-based development environment with integrated AI agent capabilities. The system combines VS Code (via code-server), a multi-agent LangGraph workflow, and secure sandboxed execution to provide an intelligent coding assistant.

## Component Architecture

```
┌───────────────────────────────────────────────────────────────┐
│                         Nginx Reverse Proxy                    │
│                           Port 8080                            │
│   Routes: /, /api/*, /ide/*, /preview/*                       │
└───┬──────────────────┬────────────────┬───────────────────┬───┘
    │                  │                │                   │
┌───▼────────┐  ┌──────▼──────┐  ┌─────▼─────┐  ┌─────────▼────────┐
│  Web UI    │  │  API Server │  │    IDE    │  │  Preview Proxy   │
│  React     │  │  FastAPI    │  │code-server│  │   (Sandbox)      │
│  Port 3000 │  │  Port 8000  │  │ Port 8443 │  │                  │
└────────────┘  └──────┬──────┘  └───────────┘  └──────────────────┘
                       │
              ┌────────┴─────────┐
              │                  │
        ┌─────▼──────┐    ┌─────▼─────────┐
        │  Auth &    │    │ Agent Service │
        │  User Mgmt │    │  LangGraph    │
        └────────────┘    │  Port 8001    │
                          └───────┬───────┘
                                  │
                    ┌─────────────┼─────────────┐
                    │             │             │
            ┌───────▼───┐  ┌──────▼──────┐  ┌──▼────────┐
            │  Planner  │  │    Coder    │  │  Tester   │
            │   Agent   │  │    Agent    │  │   Agent   │
            └───────────┘  └──────┬──────┘  └───────────┘
                                  │
                          ┌───────▼────────┐
                          │  Model Router  │
                          │  LOCAL_FIRST   │
                          └───┬────────┬───┘
                              │        │
                    ┌─────────▼──┐  ┌──▼────────┐
                    │   vLLM     │  │  OpenAI   │
                    │  (Local)   │  │   (Cloud) │
                    └────────────┘  └───────────┘
```

### Data Stores

```
┌──────────────┐     ┌───────────────┐     ┌─────────────┐
│  PostgreSQL  │     │     Redis     │     │  Workspace  │
│  + pgvector  │     │               │     │   Volume    │
│              │     │               │     │             │
│  - Users     │     │  - Cache      │     │  - Code     │
│  - Orgs      │     │  - Sessions   │     │  - Files    │
│  - Memory    │     │  - Queue      │     │  - Artifacts│
└──────────────┘     └───────────────┘     └─────────────┘
```

## Core Components

### 1. Web UI (React)
- **Purpose**: User interface for chat/agent interaction
- **Tech**: React 18, TypeScript
- **Features**:
  - Chat interface for task submission
  - Real-time agent status updates
  - Code preview and editing

### 2. API Server (FastAPI)
- **Purpose**: Backend API, authentication, orchestration
- **Tech**: FastAPI, SQLAlchemy, asyncpg
- **Responsibilities**:
  - JWT authentication
  - User/organization management
  - API key management
  - Rate limiting
  - Agent workflow coordination

### 3. Agent Service (LangGraph)
- **Purpose**: AI agent orchestration and execution
- **Tech**: LangGraph, LangChain, OpenAI/vLLM
- **Components**:
  - **Planner Agent**: Task decomposition into steps
  - **Coder Agent**: Code generation
  - **Tester Agent**: Code validation
  - **Model Router**: LOCAL_FIRST routing strategy
  - **Memory Store**: pgvector for context retrieval

### 4. Code-server (IDE)
- **Purpose**: VS Code web interface
- **Tech**: code-server (VS Code OSS)
- **Features**:
  - Full VS Code experience in browser
  - Extensions support
  - Shared workspace with agents

### 5. Sandbox
- **Purpose**: Secure code execution environment
- **Tech**: Docker with security constraints
- **Security Features**:
  - Non-root user (UID 1001)
  - Seccomp profile (syscall filtering)
  - Resource limits (1GB RAM, 1 CPU)
  - Network isolation (bridge mode)

## LLM Routing Strategy: LOCAL_FIRST

The system implements intelligent model routing with three policies:

### LOCAL_FIRST (Default)
```
Request → Try vLLM (Local GPU)
            ↓ (on failure)
          OpenAI API (Cloud)
```

**Advantages**:
- Cost-effective (free local inference)
- Low latency for successful local calls
- Automatic fallback ensures reliability
- Best for development with GPU available

### CLOUD_ONLY
```
Request → OpenAI API (Cloud)
```

**Use when**:
- No GPU available
- Guaranteed best quality needed
- Local inference unreliable

### LOCAL_ONLY
```
Request → vLLM (Local GPU)
            ↓ (on failure)
          FAIL
```

**Use when**:
- Air-gapped environment
- Privacy requirements
- Cost constraints

## Agent Workflow (LangGraph)

```
[User Task]
     ↓
┌────▼─────────┐
│   Planner    │  Breaks task into steps
│              │  Output: [{step1}, {step2}, ...]
└────┬─────────┘
     ↓
┌────▼─────────┐
│    Coder     │  Implements current step
│              │  Writes files to /workspace
└────┬─────────┘
     ↓
┌────▼─────────┐
│   Tester     │  Validates code
│              │  PASS/FAIL assessment
└────┬─────────┘
     ↓
  [Decision]
     ├──► More steps? → Back to Coder
     └──► Complete → Return result
```

### Checkpointing & Human-in-Loop

LangGraph checkpoints enable human approval for dangerous operations:

```
[Agent wants to run shell command]
          ↓
    [Checkpoint]
          ↓
  [Wait for approval]
          ↓
   [User approves/rejects]
          ↓
    [Continue or abort]
```

Configured in `policies/default.yaml`:
```yaml
require_approval_for:
  - shell_run
  - file_delete
  - network_access
```

## Memory System (pgvector)

The agent uses vector embeddings for context storage and retrieval:

1. **Store**: User interactions, code snippets, decisions
2. **Embed**: OpenAI text-embedding-ada-002 (1536 dimensions)
3. **Index**: pgvector with L2 distance
4. **Retrieve**: Top-K similar contexts for each query

**Usage**:
```python
# Insert memory
vector_store.insert(user_id, content, metadata)

# Retrieve similar contexts
memories = vector_store.retrieve(user_id, query, limit=5)
```

## Security Architecture

### Sandbox Security Layers

1. **User Isolation**: Runs as non-root user (sandbox:1001)
2. **Seccomp**: Syscall filtering (whitelist approach)
3. **Resource Limits**: 
   - Memory: 1GB
   - CPU: 1.0 core
   - Timeout: 300s per operation
4. **Network**: Bridge mode (isolated from host)
5. **Filesystem**: Workspace volume (read/write), no host access

### API Security

- JWT tokens (HS256)
- Token expiry (24 hours default)
- Password hashing (bcrypt)
- CORS configuration
- Rate limiting (via Redis)

## Data Flow

### 1. User Submits Task
```
Web UI → Nginx → API Server → Agent Service
```

### 2. Agent Processing
```
Agent Service:
  1. Receive task
  2. Query memory for context
  3. Route to Planner agent
  4. Planner creates step list
  5. For each step:
     a. Coder generates code
     b. Write to /workspace
     c. Tester validates
     d. Checkpoint if needed
  6. Return result
```

### 3. Code Execution
```
Agent → Tools (shell_run, pytest_run, etc.)
     → Docker exec in Sandbox
     → Return output to Agent
```

### 4. Web Preview
```
User requests /preview/index.html
  → Nginx routes to Sandbox
  → Sandbox serves from /workspace
  → User sees live preview
```

## Deployment Model

### Docker Compose Services

| Service | Image | Purpose |
|---------|-------|---------|
| nginx | nginx:alpine | Reverse proxy |
| web | custom | React UI |
| api | custom | FastAPI backend |
| agent | custom | LangGraph service |
| code-server | codercom/code-server | VS Code web |
| sandbox | custom | Execution env |
| postgres | pgvector/pgvector | Database |
| redis | redis:alpine | Cache/queue |

### Network Topology

All services on `webide_network` bridge network:
- Internal DNS resolution
- Isolated from host (except exposed ports)
- Services communicate via service names

### Storage

- **postgres_data**: Database persistence
- **redis_data**: Redis persistence  
- **shared_workspace**: Code files shared between IDE, Agent, Sandbox
- **code_server_config**: VS Code settings

## Configuration

Central configuration via environment variables (`.env`):

```
OPENAI_API_KEY=...           # Required
MODEL_ROUTING_POLICY=...     # LOCAL_FIRST, CLOUD_ONLY, LOCAL_ONLY
SECRET_KEY=...               # JWT signing key
IDE_PASSWORD=...             # IDE access password
```

Agent behavior via `policies/default.yaml`:
- Model selection
- Tool permissions
- Resource limits
- Prompt templates

## Scaling Considerations

For production scale:

1. **API Server**: Horizontal scaling (multiple replicas)
2. **Agent Service**: Queue-based task distribution (Celery/Redis)
3. **Database**: Read replicas, connection pooling
4. **Sandbox**: Kubernetes pods with dynamic scaling
5. **Storage**: S3/Object storage for workspace persistence

---

**Version**: 1.0.0  
**Last Updated**: November 2025
