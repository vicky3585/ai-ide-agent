
# Operations Runbook

Complete guide for deploying, operating, and troubleshooting the Web IDE Agent system.

## Table of Contents

1. [Initial Setup](#initial-setup)
2. [GPU Setup & Local Inference](#gpu-setup--local-inference)
3. [IDE Shell Bring-up](#ide-shell-bring-up)
4. [Service Management](#service-management)
5. [Troubleshooting](#troubleshooting)
6. [Monitoring](#monitoring)
7. [Backup & Recovery](#backup--recovery)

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

## GPU Setup & Local Inference

Run AI models locally with vLLM for privacy, cost savings, and offline capability. This section covers NVIDIA GPU setup and vLLM configuration.

### Target Hardware

**Recommended GPU**: NVIDIA RTX 3060 (12GB VRAM) or better

**Compatible GPUs**:
- RTX 3060, 3070, 3080, 3090
- RTX 4060 Ti, 4070, 4080, 4090
- Tesla T4, A10, A100
- Any NVIDIA GPU with 8GB+ VRAM and compute capability 7.0+

### Step 1: Install NVIDIA Drivers

#### Ubuntu 24.04+

```bash
# Check if NVIDIA GPU is detected
lspci | grep -i nvidia

# Install NVIDIA drivers (recommended: latest stable)
sudo apt-get update
sudo apt-get install -y nvidia-driver-535

# Reboot
sudo reboot

# After reboot, verify installation
nvidia-smi
# Should show GPU info, driver version, CUDA version
```

#### Manual Driver Installation (if needed)

```bash
# Download from NVIDIA website
# https://www.nvidia.com/Download/index.aspx

# Make executable and run
chmod +x NVIDIA-Linux-x86_64-*.run
sudo ./NVIDIA-Linux-x86_64-*.run

# Verify
nvidia-smi
```

### Step 2: Install NVIDIA Container Toolkit

This enables Docker to access your GPU.

```bash
# Add NVIDIA package repositories
distribution=$(. /etc/os-release;echo $ID$VERSION_ID)
curl -fsSL https://nvidia.github.io/libnvidia-container/gpgkey | sudo gpg --dearmor -o /usr/share/keyrings/nvidia-container-toolkit-keyring.gpg
curl -s -L https://nvidia.github.io/libnvidia-container/$distribution/libnvidia-container.list | \
    sed 's#deb https://#deb [signed-by=/usr/share/keyrings/nvidia-container-toolkit-keyring.gpg] https://#g' | \
    sudo tee /etc/apt/sources.list.d/nvidia-container-toolkit.list

# Install
sudo apt-get update
sudo apt-get install -y nvidia-container-toolkit

# Configure Docker to use NVIDIA runtime
sudo nvidia-ctk runtime configure --runtime=docker
sudo systemctl restart docker

# Test GPU access in Docker
docker run --rm --gpus all nvidia/cuda:12.1.0-base-ubuntu22.04 nvidia-smi
# Should show same output as nvidia-smi on host
```

### Step 3: Configure vLLM Model

Edit `.env` file to configure your model:

```bash
# Model Selection (choose based on VRAM)
# For RTX 3060 (12GB) - Recommended:
VLLM_MODEL=deepseek-ai/deepseek-coder-6.7b-instruct

# Alternative models for 12GB VRAM:
# VLLM_MODEL=meta-llama/Llama-2-7b-chat-hf
# VLLM_MODEL=mistralai/Mistral-7B-Instruct-v0.2
# VLLM_MODEL=codellama/CodeLlama-7b-Instruct-hf

# For 16GB+ VRAM:
# VLLM_MODEL=meta-llama/Llama-2-13b-chat-hf
# VLLM_MODEL=mistralai/Mixtral-8x7B-Instruct-v0.1  # Needs 24GB+

# vLLM Configuration
VLLM_MAX_LENGTH=4096              # Max context length
VLLM_GPU_MEMORY=0.90              # Use 90% of GPU memory
VLLM_MAX_SEQS=16                  # Concurrent sequences
VLLM_TENSOR_PARALLEL=1            # Use 1 GPU (increase for multi-GPU)
CUDA_VISIBLE_DEVICES=0            # Which GPU to use (0=first)

# Model Routing Policy (IMPORTANT!)
# LOCAL_FIRST: Try vLLM first, fallback to OpenAI on failure (recommended)
# LOCAL_ONLY: Only use vLLM, fail if unavailable (offline mode)
# CLOUD_ONLY: Only use OpenAI, ignore vLLM
MODEL_ROUTING_POLICY=LOCAL_FIRST

# Still set OpenAI key for fallback (LOCAL_FIRST mode)
OPENAI_API_KEY=your-openai-api-key-here
```

### Step 4: Model Selection Guide

| Model | VRAM Required | Speed | Quality | Best For |
|-------|---------------|-------|---------|----------|
| **DeepSeek-Coder-6.7B** | 8GB | Fast | Very Good | Coding tasks (recommended) |
| **Mistral-7B-Instruct** | 10GB | Fast | Good | General purpose, fast responses |
| **Llama-2-7B-Chat** | 10GB | Medium | Good | Balanced performance |
| **CodeLlama-7B** | 10GB | Fast | Very Good | Code generation |
| **Llama-2-13B-Chat** | 16GB | Slow | Excellent | High quality, need more VRAM |

**For RTX 3060 (12GB)**: We recommend **DeepSeek-Coder-6.7B-Instruct** - it's optimized for coding, fits comfortably in 12GB, and performs excellently for code generation tasks.

### Step 5: Start vLLM Service

**One-liner bring-up command:**

```bash
# Start all services including vLLM (with GPU profile)
docker compose --profile gpu up -d

# Or start just vLLM
docker compose --profile gpu up -d vllm
```

**Initial startup** will download the model (~13GB for DeepSeek-Coder-6.7B). This happens once.

```bash
# Monitor vLLM startup (first time will be slow)
docker compose logs -f vllm

# You should see:
# - "Downloading model..." (first time only)
# - "Loading model weights..."
# - "Model loaded successfully"
# - "Uvicorn running on http://0.0.0.0:8000"

# Wait for health check to pass (can take 2-5 minutes first time)
```

### Step 6: Verify vLLM is Ready

```bash
# 1. Check container status
docker compose ps vllm
# Should show "Up" and "healthy"

# 2. Check health endpoint
curl http://localhost:8000/health
# Should return: {"status":"ok"}

# 3. Check available models
curl http://localhost:8000/v1/models
# Should list your configured model

# 4. Test inference via agent
curl http://localhost:8001/health/vllm
# Should show vLLM as available

# 5. Test actual inference
curl http://localhost:8001/test/vllm \
  -X POST \
  -H "Content-Type: application/json" \
  -d '{"prompt": "Write a Python function to add two numbers"}'

# Should return generated code
```

### Step 7: Verify Model Routing

```bash
# Check agent logs to see which model is being used
docker compose logs -f agent

# Look for these log patterns:
# ✅ [ROUTER] Local vLLM success for coder
# ⚠️  [ROUTER] Local vLLM failed, trying OpenAI
# ✅ [ROUTER] OpenAI success for coder
```

### Running in LOCAL_ONLY Mode (Fully Offline)

For complete privacy or offline operation:

```bash
# 1. Update .env
MODEL_ROUTING_POLICY=LOCAL_ONLY

# 2. Ensure vLLM is running
docker compose --profile gpu up -d vllm

# 3. Restart agent to pick up new policy
docker compose restart agent

# 4. Verify LOCAL_ONLY mode
docker compose logs agent | grep ROUTER
# Should show: "LOCAL_ONLY mode but vLLM unavailable!" if vLLM not ready
# Or: "vLLM client initialized" if ready

# 5. Test (will fail if vLLM unavailable)
curl http://localhost:8001/test/vllm -X POST
```

### Model Download & Cache

Models are cached in Docker volume `vllm_cache`:

```bash
# Check cache size
docker system df -v | grep vllm_cache

# Clear cache (will re-download model on next start)
docker volume rm web-ide-agent_vllm_cache

# Pre-download model (optional, to avoid waiting on first start)
docker compose --profile gpu run --rm vllm python3 -c "
from transformers import AutoTokenizer, AutoModelForCausalLM
model_name = 'deepseek-ai/deepseek-coder-6.7b-instruct'
print(f'Downloading {model_name}...')
tokenizer = AutoTokenizer.from_pretrained(model_name)
model = AutoModelForCausalLM.from_pretrained(model_name)
print('Download complete!')
"
```

### Performance Tuning

#### For RTX 3060 (12GB VRAM):

```bash
# Conservative (stable, slower)
VLLM_GPU_MEMORY=0.85
VLLM_MAX_SEQS=8
VLLM_MAX_LENGTH=2048

# Balanced (recommended)
VLLM_GPU_MEMORY=0.90
VLLM_MAX_SEQS=16
VLLM_MAX_LENGTH=4096

# Aggressive (faster, may OOM)
VLLM_GPU_MEMORY=0.95
VLLM_MAX_SEQS=32
VLLM_MAX_LENGTH=4096
```

#### Monitor GPU Usage:

```bash
# Watch GPU memory in real-time
watch -n 1 nvidia-smi

# Check vLLM memory usage
docker stats webide_vllm
```

#### If you get OOM (Out of Memory) errors:

```bash
# 1. Reduce GPU memory utilization
VLLM_GPU_MEMORY=0.85

# 2. Reduce max sequences
VLLM_MAX_SEQS=8

# 3. Reduce context length
VLLM_MAX_LENGTH=2048

# 4. Use a smaller model
VLLM_MODEL=mistralai/Mistral-7B-Instruct-v0.2  # Smaller than DeepSeek
```

### Troubleshooting vLLM

#### Issue: "CUDA out of memory"

```bash
# Solution 1: Reduce GPU memory utilization
VLLM_GPU_MEMORY=0.80

# Solution 2: Switch to smaller model
VLLM_MODEL=meta-llama/Llama-2-7b-chat-hf

# Solution 3: Clear GPU memory
docker compose --profile gpu restart vllm

# Solution 4: Check what's using GPU
nvidia-smi
# Kill other GPU processes if needed
```

#### Issue: "Could not initialize CUDA"

```bash
# Check NVIDIA driver
nvidia-smi

# Check container can access GPU
docker run --rm --gpus all nvidia/cuda:12.1.0-base-ubuntu22.04 nvidia-smi

# Verify nvidia-container-toolkit
sudo systemctl status docker
sudo nvidia-ctk runtime configure --runtime=docker
sudo systemctl restart docker
```

#### Issue: vLLM container won't start

```bash
# Check logs
docker compose logs vllm

# Common causes:
# 1. No GPU access
docker compose --profile gpu up vllm
# Must use --profile gpu or it won't start

# 2. Model download failed
# Delete cache and retry
docker volume rm web-ide-agent_vllm_cache

# 3. Insufficient VRAM
# Use smaller model or reduce memory settings
```

#### Issue: "Model not found" or 401 errors

```bash
# Some models require HuggingFace authentication
# Create account at https://huggingface.co/
# Get access token from https://huggingface.co/settings/tokens

# Add to .env:
HUGGING_FACE_HUB_TOKEN=hf_your_token_here

# Restart vLLM
docker compose --profile gpu restart vllm
```

### Sample Offline Prompts

Test these prompts in LOCAL_ONLY mode:

```bash
# 1. Simple function
curl http://localhost:8001/test/vllm -X POST \
  -d 'prompt=Write a Python function to calculate fibonacci numbers'

# 2. Code review
curl http://localhost:8001/test/vllm -X POST \
  -d 'prompt=Review this code and suggest improvements: def add(a,b): return a+b'

# 3. Bug fix
curl http://localhost:8001/test/vllm -X POST \
  -d 'prompt=Fix this bug: for i in range(10) print(i)'

# 4. Documentation
curl http://localhost:8001/test/vllm -X POST \
  -d 'prompt=Write docstring for this function: def process_data(data): return [x*2 for x in data]'
```

### Multi-GPU Setup (Optional)

If you have multiple GPUs:

```bash
# 1. Check available GPUs
nvidia-smi -L

# 2. Configure tensor parallelism in .env
VLLM_TENSOR_PARALLEL=2  # Use 2 GPUs
CUDA_VISIBLE_DEVICES=0,1  # Which GPUs to use

# 3. Update docker-compose.yml
# Change count: 1 to count: 2 or count: all

# 4. Restart vLLM
docker compose --profile gpu restart vllm
```

### Cost Comparison

**Local vLLM (RTX 3060)**:
- Hardware: $300 (one-time)
- Power: ~$0.05/hour (170W @ $0.30/kWh)
- No per-token costs
- **Break-even**: ~200 hours of inference vs GPT-4

**OpenAI (CLOUD_ONLY)**:
- GPT-3.5: $0.001/1K tokens (~$0.03/request)
- GPT-4: $0.03/1K tokens (~$0.90/request)
- No hardware costs

**Recommendation**: Use LOCAL_FIRST for best of both worlds:
- Fast local inference for most tasks
- Cloud fallback for complex tasks or when offline
- Significant cost savings at scale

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
