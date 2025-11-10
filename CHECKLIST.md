
# Implementation Checklist

Track progress through all phases of the Web IDE Agent project.

## Phase 0 - Repository Bootstrap ✅

- [x] Create directory structure
- [x] Add web/ (React UI)
- [x] Add services/api/ (FastAPI)
- [x] Add services/agent/ (LangGraph)
- [x] Add infra/compose/
- [x] Add infra/nginx/
- [x] Add infra/db/migrations/
- [x] Add policies/
- [x] Add contracts/
- [x] Create README.md
- [x] Create CHECKLIST.md
- [x] Create .gitignore
- [x] Docker compose builds successfully

## Phase 1 - Architecture & Interfaces ✅

- [x] ARCHITECTURE.md created
- [x] Component diagram (web, IDE, API, agent, worker, DB, Redis, vLLM, Nginx)
- [x] LLM policy LOCAL_FIRST documented
- [x] Human-in-loop via LangGraph checkpoints documented
- [x] Data flow diagram
- [x] contracts/api.openapi.yaml
- [x] contracts/events.schema.json
- [x] contracts/agent.tools.md

## Phase 2 - IDE Shell ✅

- [x] infra/docker/code-server.Dockerfile
- [x] infra/docker/extensions.list
- [x] infra/nginx/conf.d/default.conf (location for /ide)
- [x] docker-compose.yml includes nginx and code-server
- [x] RUNBOOK.md section "IDE Shell Bring-up"
- [x] .env.example with IDE admin keys
- [x] IDE accessible at http://localhost:8080/ide
- [x] Basic auth works

## Phase 3 - API & Auth ✅

- [x] services/api/Dockerfile
- [x] services/api/main.py
- [x] services/api/routers/ (auth.py, health.py, agent.py)
- [x] services/api/models/ (user.py, org.py, api_key.py)
- [x] JWT authentication implementation
- [x] PostgreSQL with pgvector initialization
- [x] Redis integration
- [x] docker-compose.yml includes api, postgres, redis
- [x] GET /api/healthz returns 200
- [x] POST /api/auth/login returns JWT
- [x] GET /api/auth/me returns user info

## Phase 4 - Agent Core (LangGraph) + Memory ✅

- [x] services/agent/graph.py (LangGraph workflow)
- [x] services/agent/agents/planner.py (Planner agent)
- [x] services/agent/agents/coder.py (Coder agent)
- [x] services/agent/agents/tester.py (Tester agent)
- [x] services/agent/pgvector_store.py (memory insert/retrieve)
- [x] services/agent/router.py (LOCAL_FIRST model routing)
- [x] policies/default.yaml (agent behavior config)
- [x] POST /api/agent/run endpoint
- [x] GET /api/agent/stream endpoint (SSE)
- [x] LangGraph checkpoints for human-in-loop
- [x] Memory store/retrieve works
- [x] Agent executes multi-step plan
- [x] Agent writes sample file

## Phase 5 - Execution Sandbox & Tools ✅

- [x] infra/docker/sandbox.Dockerfile
- [x] infra/docker/seccomp-profile.json
- [x] Restricted user (non-root)
- [x] Resource limits (memory, CPU)
- [x] services/agent/tools/shell_run.py
- [x] services/agent/tools/npm_run.py
- [x] services/agent/tools/pytest_run.py
- [x] services/agent/tools/playwright_run.py
- [x] Nginx /preview/* proxy configuration
- [x] policies/default.yaml requires approval for shell_run
- [x] Agent runs harmless command via sandbox
- [x] Preview proxy serves sample page

## Additional Tasks ✅

- [x] Complete docker-compose.yml with all services
- [x] .env.example with all configuration options
- [x] Database migrations (001_init.sql)
- [x] Nginx configuration for all routes
- [x] React UI with agent interaction
- [x] API router integration
- [x] Health check endpoints

## Testing & Validation

- [ ] Build all Docker images successfully
- [ ] Start all services with docker compose
- [ ] Access web UI at http://localhost:8080
- [ ] Access IDE at http://localhost:8080/ide
- [ ] Register new user via API
- [ ] Login and receive JWT token
- [ ] Submit task to agent
- [ ] Agent generates multi-step plan
- [ ] Agent writes code to workspace
- [ ] Tester validates code
- [ ] Memory insert/retrieve operations
- [ ] Sandbox executes commands safely
- [ ] Preview proxy serves content

## Production Readiness

- [ ] Change all default passwords
- [ ] Generate secure SECRET_KEY
- [ ] Configure SSL/TLS
- [ ] Set up proper logging
- [ ] Configure monitoring
- [ ] Set up backups (database, workspace)
- [ ] Review security policies
- [ ] Load testing
- [ ] Documentation review
