# Quick Start Guide

Get the Web IDE Agent up and running in 5 minutes!

## Prerequisites

- Ubuntu 24.04+ (or compatible Linux)
- Docker and Docker Compose installed
- OpenAI API key

## Installation

### 1. Setup Environment

```bash
cd /home/ubuntu/web-ide-agent

# Run setup script
bash scripts/setup.sh

# Edit .env and add your OpenAI API key
nano .env
```

**Important**: Set your `OPENAI_API_KEY` in `.env`:
```
OPENAI_API_KEY=sk-your-actual-key-here
```

### 2. Start Services

```bash
# Build and start all services
docker compose up -d

# Check status
docker compose ps

# All services should show "Up" status:
# - nginx
# - web
# - api
# - agent
# - code-server
# - sandbox
# - postgres
# - redis
```

### 3. Verify Installation

```bash
# Run automated tests
bash scripts/test-system.sh

# Should see all tests passing ✓
```

## Access the System

Open your browser and navigate to:

- **Web UI**: http://localhost:8080
- **IDE**: http://localhost:8080/ide (password: admin)
- **API Docs**: http://localhost:8080/api/healthz

## First Agent Task

### Via Web UI

1. Go to http://localhost:8080
2. Register a new account
3. Login with your credentials
4. In the chat input, type: "Create a Python hello world script"
5. Click Send
6. Watch the agent plan, code, and test!

### Via API (curl)

```bash
# 1. Register user
curl -X POST http://localhost:8080/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","username":"test","password":"test123"}'

# 2. Login
TOKEN=$(curl -X POST http://localhost:8080/api/auth/login \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=test&password=test123" | grep -o '"access_token":"[^"]*"' | cut -d'"' -f4)

# 3. Submit task
curl -X POST http://localhost:8080/api/agent/run \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"task":"Create a Python script that prints hello world"}'
```

## Using the IDE

1. Go to http://localhost:8080/ide
2. Enter password: `admin` (or your IDE_PASSWORD from .env)
3. Open folder: `/workspace`
4. You'll see any files created by the agent!

## Preview Web Pages

1. Agent creates `index.html` in workspace
2. Access at: http://localhost:8080/preview/index.html
3. Try the sample: http://localhost:8080/preview/index.html

## Common Commands

```bash
# View logs
docker compose logs -f agent

# Restart a service
docker compose restart agent

# Stop everything
docker compose down

# Stop and remove data
docker compose down -v

# Rebuild after changes
docker compose build
docker compose up -d
```

## Troubleshooting

### Services won't start

```bash
# Check logs
docker compose logs

# Common issues:
# - Port 8080 already in use
sudo lsof -i :8080

# - Missing OpenAI API key
cat .env | grep OPENAI_API_KEY
```

### Agent errors

```bash
# Check agent service logs
docker compose logs agent

# Verify OpenAI API key is valid
docker compose exec agent env | grep OPENAI_API_KEY
```

### Can't access IDE

```bash
# Verify code-server is running
docker compose ps code-server

# Check Nginx is routing correctly
docker compose logs nginx | grep /ide
```

## What's Next?

1. Read [ARCHITECTURE.md](ARCHITECTURE.md) to understand the system
2. Check [RUNBOOK.md](RUNBOOK.md) for operational procedures
3. Review [contracts/](contracts/) for API specifications
4. Explore [policies/default.yaml](policies/default.yaml) for agent configuration

## Example Tasks to Try

Ask the agent to:

- "Create a Python web server using Flask"
- "Write a React component for a todo list"
- "Create a Node.js Express API with two endpoints"
- "Write pytest tests for a calculator function"
- "Create an HTML page with a form"

## Getting Help

- Check logs: `docker compose logs -f`
- Run tests: `bash scripts/test-system.sh`
- Review documentation in [RUNBOOK.md](RUNBOOK.md)

---

**Tip**: The agent uses LOCAL_FIRST policy by default. It tries vLLM (local GPU) first, then falls back to OpenAI. If you don't have a GPU, it will use OpenAI API directly.

**Note**: For production use, change all default passwords and secrets in `.env`!
