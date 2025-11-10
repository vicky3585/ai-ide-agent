
# Operations Runbook

Complete guide for deploying, operating, and troubleshooting the Web IDE Agent system.

## Table of Contents

1. [Initial Setup](#initial-setup)
2. [IDE Shell Bring-up](#ide-shell-bring-up)
3. [Service Management](#service-management)
4. [Troubleshooting](#troubleshooting)
5. [Monitoring](#monitoring)
6. [Backup & Recovery](#backup--recovery)

---

## Initial Setup

### Prerequisites

```bash
# Ubuntu 24.04+
sudo apt-get update
sudo apt-get install -y docker.io docker-compose git

# Start Docker
sudo systemctl start docker
sudo systemctl enable docker

# Add user to docker group
sudo usermod -aG docker $USER
# Log out and back in for group changes
```

### Installation

```bash
# Navigate to project
cd /home/ubuntu/web-ide-agent

# Create environment file
cp .env.example .env

# IMPORTANT: Edit .env and set:
# - OPENAI_API_KEY (required)
# - SECRET_KEY (generate with: openssl rand -hex 32)
# - IDE_PASSWORD (change from default)
nano .env

# Build all images
docker compose build

# Start services
docker compose up -d

# Check status
docker compose ps
```

### First-Time Database Setup

Database migrations run automatically on first start via `initdb.d`:

```bash
# Verify database is ready
docker compose logs postgres | grep "database system is ready"

# Connect to database
docker compose exec postgres psql -U postgres -d webide

# Verify tables
\dt
# Should show: users, organizations, api_keys, agent_memory
\q
```

---

## IDE Shell Bring-up

### Step 1: Verify Code-server Running

```bash
# Check code-server status
docker compose ps code-server
# Should show "Up"

# Check logs
docker compose logs code-server
# Should show "HTTP server listening on..."
```

### Step 2: Access IDE

1. Open browser: `http://localhost:8080/ide`
2. Enter password (from IDE_PASSWORD in .env, default: admin)
3. You should see VS Code interface

### Step 3: Open Workspace

In VS Code web:
1. File → Open Folder
2. Navigate to `/workspace`
3. Click OK

The `/workspace` directory is shared between:
- IDE (for editing)
- Agent (for writing files)
- Sandbox (for execution)

### Step 4: Verify Extensions

Check installed extensions:
- Python
- ESLint
- Prettier
- Docker
- Tailwind CSS
- ES7 React snippets

### Troubleshooting IDE

**Issue**: Cannot access IDE at /ide

```bash
# Check Nginx config
docker compose exec nginx nginx -t

# Check Nginx logs
docker compose logs nginx | grep /ide

# Verify code-server is accessible internally
docker compose exec nginx wget -O- http://code-server:8080
```

**Issue**: IDE loads but shows errors

```bash
# Restart code-server
docker compose restart code-server

# Check workspace permissions
docker compose exec code-server ls -la /workspace
# Should be owned by coder user
```

---

## Service Management

### Starting Services

```bash
# Start all services
docker compose up -d

# Start specific service
docker compose up -d api

# View logs while starting
docker compose up
```

### Stopping Services

```bash
# Stop all services
docker compose down

# Stop but keep data
docker compose stop

# Stop specific service
docker compose stop agent
```

### Restarting Services

```bash
# Restart all
docker compose restart

# Restart specific
docker compose restart api agent
```

### Viewing Logs

```bash
# All services
docker compose logs -f

# Specific service
docker compose logs -f agent

# Last 100 lines
docker compose logs --tail=100 api

# Since specific time
docker compose logs --since 2025-11-10T10:00:00 agent
```

### Updating Services

```bash
# Pull latest code
git pull

# Rebuild specific service
docker compose build api

# Restart updated service
docker compose up -d api

# Or rebuild and restart all
docker compose down
docker compose build
docker compose up -d
```

---

## Troubleshooting

### Health Checks

```bash
# API health
curl http://localhost:8080/api/healthz

# Database health
curl http://localhost:8080/api/health/db

# Redis health
curl http://localhost:8080/api/health/redis

# Agent health
curl http://localhost:8001/health
```

### Common Issues

#### 1. Services won't start

```bash
# Check which service is failing
docker compose ps

# View logs
docker compose logs [service_name]

# Common causes:
# - Port already in use
sudo lsof -i :8080
# - Missing environment variables
docker compose config
# - Database not ready
docker compose logs postgres
```

#### 2. Agent service errors

```bash
# Check agent logs
docker compose logs agent

# Common issues:
# - OpenAI API key missing/invalid
docker compose exec agent env | grep OPENAI_API_KEY

# - Database connection failed
docker compose exec agent ping postgres

# - vLLM not available (expected if no GPU)
# Agent should fallback to OpenAI automatically
```

#### 3. Database connection errors

```bash
# Check postgres is running
docker compose ps postgres

# Test connection
docker compose exec api python -c "
from database import engine
import asyncio
async def test():
    async with engine.begin() as conn:
        result = await conn.execute('SELECT 1')
        print('OK')
asyncio.run(test())
"

# Check connection string
docker compose exec api env | grep DATABASE_URL
```

#### 4. Sandbox execution fails

```bash
# Check sandbox is running
docker compose ps sandbox

# Test sandbox manually
docker compose exec sandbox ls -la /workspace

# Run command in sandbox
docker compose exec sandbox python3 -c "print('test')"

# Check resource limits
docker inspect webide_sandbox | grep -A 10 Resources
```

#### 5. Memory/pgvector issues

```bash
# Verify pgvector extension
docker compose exec postgres psql -U postgres -d webide -c "SELECT * FROM pg_extension WHERE extname='vector';"

# Check agent_memory table
docker compose exec postgres psql -U postgres -d webide -c "\d agent_memory"

# Test vector operations
docker compose exec postgres psql -U postgres -d webide -c "SELECT COUNT(*) FROM agent_memory;"
```

---

## Monitoring

### Service Status

```bash
# Overview
docker compose ps

# Resource usage
docker stats

# Disk usage
docker system df
```

### Database Monitoring

```bash
# Connect to database
docker compose exec postgres psql -U postgres -d webide

# Check table sizes
SELECT schemaname, tablename, pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) AS size
FROM pg_tables
WHERE schemaname NOT IN ('pg_catalog', 'information_schema')
ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC;

# Active connections
SELECT count(*) FROM pg_stat_activity;

# Memory usage
SELECT * FROM agent_memory ORDER BY created_at DESC LIMIT 10;
```

### Redis Monitoring

```bash
# Connect to Redis
docker compose exec redis redis-cli

# Check keys
KEYS *

# Memory info
INFO memory

# Stats
INFO stats
```

### Application Logs

Important log locations:
- API: `docker compose logs api`
- Agent: `docker compose logs agent`
- Nginx: `docker compose logs nginx`

Key log patterns to monitor:
- Errors: `grep ERROR`
- Agent runs: `grep "PLANNER\|CODER\|TESTER"`
- Auth failures: `grep "401\|403"`

---

## Backup & Recovery

### Database Backup

```bash
# Backup to file
docker compose exec postgres pg_dump -U postgres webide > backup_$(date +%Y%m%d_%H%M%S).sql

# Backup with gzip
docker compose exec postgres pg_dump -U postgres webide | gzip > backup_$(date +%Y%m%d_%H%M%S).sql.gz

# Automated daily backups (add to cron)
0 2 * * * cd /home/ubuntu/web-ide-agent && docker compose exec postgres pg_dump -U postgres webide | gzip > backups/backup_$(date +\%Y\%m\%d).sql.gz
```

### Database Restore

```bash
# From uncompressed backup
docker compose exec -T postgres psql -U postgres webide < backup.sql

# From gzipped backup
gunzip -c backup.sql.gz | docker compose exec -T postgres psql -U postgres webide

# Drop and recreate database if needed
docker compose exec postgres psql -U postgres -c "DROP DATABASE IF EXISTS webide;"
docker compose exec postgres psql -U postgres -c "CREATE DATABASE webide;"
```

### Workspace Backup

```bash
# Backup workspace volume
docker run --rm -v web-ide-agent_shared_workspace:/data -v $(pwd):/backup ubuntu tar czf /backup/workspace_$(date +%Y%m%d_%H%M%S).tar.gz /data

# Restore workspace
docker run --rm -v web-ide-agent_shared_workspace:/data -v $(pwd):/backup ubuntu tar xzf /backup/workspace_backup.tar.gz -C /
```

### Full System Backup

```bash
# Backup script
#!/bin/bash
BACKUP_DIR="backups/$(date +%Y%m%d_%H%M%S)"
mkdir -p $BACKUP_DIR

# Database
docker compose exec postgres pg_dump -U postgres webide | gzip > $BACKUP_DIR/database.sql.gz

# Workspace
docker run --rm -v web-ide-agent_shared_workspace:/data -v $(pwd)/$BACKUP_DIR:/backup ubuntu tar czf /backup/workspace.tar.gz /data

# Configuration
cp .env $BACKUP_DIR/
cp docker-compose.yml $BACKUP_DIR/

echo "Backup completed: $BACKUP_DIR"
```

---

## Performance Tuning

### Database Optimization

```sql
-- In postgres container
-- Analyze tables
ANALYZE;

-- Vacuum to reclaim space
VACUUM FULL;

-- Update pgvector index
REINDEX TABLE agent_memory;
```

### Agent Performance

- Adjust `MODEL_ROUTING_POLICY` based on GPU availability
- Increase timeout for complex tasks in `policies/default.yaml`
- Monitor token usage and adjust `max_tokens` in router.py

### Resource Limits

Edit `docker-compose.yml`:

```yaml
sandbox:
  mem_limit: 2g  # Increase if needed
  cpus: 2.0      # Increase for more parallelism
```

---

**Last Updated**: November 2025
