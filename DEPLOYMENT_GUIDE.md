
# Deployment Guide - Phase 8 & 9 Implementation

Complete deployment guide for CI/CD & Quality (Phase 8) and GPU & Local Hand-off (Phase 9).

## Overview

This guide covers:
- **Phase 8**: CI/CD pipeline, pre-commit hooks, and quality assurance
- **Phase 9**: GPU setup, vLLM local inference, and offline capabilities

## Table of Contents

1. [Phase 8: CI/CD & Quality](#phase-8-cicd--quality)
2. [Phase 9: GPU & Local Inference](#phase-9-gpu--local-inference)
3. [Testing & Verification](#testing--verification)
4. [Troubleshooting](#troubleshooting)

---

## Phase 8: CI/CD & Quality

### What Was Implemented

#### 1. GitHub Actions CI/CD Pipeline (`.github/workflows/ci.yml`)

**Features**:
- Matrix jobs for api, agent, and web services
- Parallel linting with ruff, black, isort (Python) and ESLint, Prettier (TypeScript/JavaScript)
- Unit tests with coverage reporting
- Docker image builds with caching
- Security scanning with Trivy
- Docker Compose validation
- Integration tests

**Jobs**:
1. `python-lint`: Runs ruff, black, isort on Python code
2. `python-tests`: Runs pytest with coverage
3. `web-lint`: Runs ESLint and Prettier on React code
4. `web-tests`: Runs Jest tests with coverage
5. `web-build`: Validates production build
6. `docker-compose-validate`: Validates docker-compose.yml
7. `docker-build`: Builds and pushes Docker images
8. `security-scan`: Scans for vulnerabilities
9. `integration-tests`: End-to-end testing

**Usage**:
```bash
# Pipeline runs automatically on:
# - Push to main/develop branches
# - Pull requests to main/develop

# View pipeline status:
# https://github.com/<your-org>/<your-repo>/actions
```

#### 2. Pre-commit Configuration (`.pre-commit-config.yaml`)

**Features**:
- Automatic code formatting on commit
- Linting before code enters repository
- Security checks with bandit
- Dockerfile linting with hadolint
- YAML/Markdown validation

**Setup**:
```bash
# Install pre-commit
pip install pre-commit

# Install git hooks
cd /home/ubuntu/web-ide-agent
pre-commit install

# Run manually on all files
pre-commit run --all-files

# Or use the setup script
./scripts/ci/setup-pre-commit.sh
```

**Hooks Included**:
- **Python**: ruff, black, isort, mypy, bandit
- **JavaScript/TypeScript**: ESLint, Prettier
- **Docker**: hadolint
- **General**: trailing whitespace, file size, private key detection

#### 3. Quality Tools & Scripts

**Files Created**:
- `pyproject.toml`: Configuration for all Python tools
- `scripts/ci/validate-all.sh`: Local validation script
- `scripts/ci/setup-pre-commit.sh`: Pre-commit setup helper
- `services/api/tests/`: Unit tests for API
- `services/agent/tests/`: Unit tests for Agent

**Usage**:
```bash
# Validate everything locally
./scripts/ci/validate-all.sh

# Run Python tests
cd services/api && pytest tests/ -v --cov
cd services/agent && pytest tests/ -v --cov

# Check code quality
cd services/api && ruff check . && black --check .
```

### Benefits

1. **Automated Quality Checks**: Catch issues before they reach production
2. **Consistent Code Style**: Enforced formatting across the team
3. **Security**: Automatic vulnerability scanning
4. **Fast Feedback**: Parallel jobs complete in minutes
5. **Cost Savings**: Prevent bugs early in development

---

## Phase 9: GPU & Local Inference

### What Was Implemented

#### 1. vLLM Docker Image (`infra/docker/vllm.Dockerfile`)

**Features**:
- CUDA 12.1 support
- Optimized for RTX 3060 (12GB VRAM)
- Pre-configured for coding models
- Health check integration

**Supported Models**:
- DeepSeek-Coder-6.7B (recommended for RTX 3060)
- Mistral-7B-Instruct
- Llama-2-7B-Chat
- CodeLlama-7B-Instruct
- Llama-2-13B-Chat (requires 16GB VRAM)

#### 2. Enhanced Model Router (`services/agent/router.py`)

**Features**:
- Three routing policies: LOCAL_FIRST, LOCAL_ONLY, CLOUD_ONLY
- Automatic retry logic (2 attempts per backend)
- Graceful fallback from vLLM to OpenAI
- Detailed logging with emojis for easy debugging
- Error handling and timeout management

**Routing Policies**:

| Policy | Behavior | Use Case |
|--------|----------|----------|
| LOCAL_FIRST | Try vLLM → fallback to OpenAI | Best balance (recommended) |
| LOCAL_ONLY | vLLM only, fail if unavailable | Offline/air-gapped |
| CLOUD_ONLY | OpenAI only | No GPU available |

#### 3. vLLM Health Monitoring (`services/agent/vllm_health.py`)

**Features**:
- Health check endpoint
- Model availability verification
- Test inference capability
- Comprehensive status reporting

**Endpoints**:
- `GET /health/vllm`: Check vLLM availability
- `POST /test/vllm`: Test inference with custom prompt

#### 4. Comprehensive RUNBOOK

**Added Section**: "GPU Setup & Local Inference"

**Content**:
- Hardware requirements and compatibility
- NVIDIA driver installation (Ubuntu 24.04+)
- nvidia-container-toolkit setup
- Model selection guide with VRAM requirements
- Performance tuning for different GPUs
- Troubleshooting common issues
- Cost comparison (local vs cloud)
- Sample offline prompts

#### 5. Enhanced Environment Configuration (`.env.example`)

**Added**:
- Detailed vLLM configuration options
- Model selection guidance
- Performance tuning parameters
- Quick start examples for each mode
- Inline documentation

---

## Testing & Verification

### Automated Testing

```bash
# Run comprehensive system tests
cd /home/ubuntu/web-ide-agent
./scripts/test-system.sh

# Expected output:
# ✅ All configuration files valid
# ✅ All Python files syntax valid
# ✅ All required files present
# ✅ Content validation passed
```

### Manual Testing

#### 1. Test CI/CD Configuration

```bash
# Validate docker-compose
python3 -c "import yaml; yaml.safe_load(open('docker-compose.yml'))"

# Validate GitHub Actions
python3 -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml'))"

# Test pre-commit locally
pre-commit run --all-files
```

#### 2. Test vLLM (if GPU available)

```bash
# Start vLLM
docker compose --profile gpu up -d vllm

# Run vLLM tests
./scripts/test-vllm.sh

# Expected output:
# ✅ vLLM health endpoint responding
# ✅ vLLM models endpoint working
# ✅ Agent can see vLLM
# ✅ Inference successful
```

#### 3. Test Model Routing

```bash
# Test LOCAL_FIRST mode (default)
curl http://localhost:8001/health/vllm

# Test inference via agent
curl -X POST http://localhost:8001/test/vllm \
  -d 'prompt=Write a Python function to add two numbers'

# Check logs to see which backend was used
docker compose logs agent | grep ROUTER
```

---

## Deployment Instructions

### Option 1: Cloud-Only (No GPU)

```bash
cd /home/ubuntu/web-ide-agent

# Configure .env
cp .env.example .env
nano .env
# Set: MODEL_ROUTING_POLICY=CLOUD_ONLY
# Set: OPENAI_API_KEY=your-key

# Start services (no GPU needed)
docker compose up -d

# Verify
curl http://localhost:8080/api/health
```

### Option 2: Local-First with GPU (Recommended)

```bash
cd /home/ubuntu/web-ide-agent

# 1. Install NVIDIA drivers (if not already)
sudo apt-get install -y nvidia-driver-535
sudo reboot

# 2. Install nvidia-container-toolkit
distribution=$(. /etc/os-release;echo $ID$VERSION_ID)
curl -fsSL https://nvidia.github.io/libnvidia-container/gpgkey | \
  sudo gpg --dearmor -o /usr/share/keyrings/nvidia-container-toolkit-keyring.gpg
curl -s -L https://nvidia.github.io/libnvidia-container/$distribution/libnvidia-container.list | \
  sed 's#deb https://#deb [signed-by=/usr/share/keyrings/nvidia-container-toolkit-keyring.gpg] https://#g' | \
  sudo tee /etc/apt/sources.list.d/nvidia-container-toolkit.list
sudo apt-get update
sudo apt-get install -y nvidia-container-toolkit
sudo nvidia-ctk runtime configure --runtime=docker
sudo systemctl restart docker

# 3. Configure .env
cp .env.example .env
nano .env
# Set: MODEL_ROUTING_POLICY=LOCAL_FIRST
# Set: VLLM_MODEL=deepseek-ai/deepseek-coder-6.7b-instruct
# Set: OPENAI_API_KEY=your-key (for fallback)

# 4. Start all services including vLLM
docker compose --profile gpu up -d

# 5. Wait for vLLM to download model (first time, ~5 minutes)
docker compose logs -f vllm

# 6. Verify
./scripts/test-vllm.sh
```

### Option 3: Local-Only (Fully Offline)

```bash
# Same as Option 2, but:
# Set: MODEL_ROUTING_POLICY=LOCAL_ONLY
# OpenAI key not required

docker compose --profile gpu up -d

# Test offline
curl -X POST http://localhost:8001/test/vllm \
  -d 'prompt=Write hello world in Python'
```

---

## Troubleshooting

### CI/CD Issues

#### Pre-commit Fails

```bash
# Update pre-commit
pip install --upgrade pre-commit

# Clear cache and retry
pre-commit clean
pre-commit run --all-files
```

#### GitHub Actions Fails

```bash
# Check workflow syntax locally
python3 -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml'))"

# Run linting locally
cd services/api && ruff check .
cd services/agent && black --check .
cd web && npm run lint
```

### vLLM Issues

#### "CUDA out of memory"

```bash
# Reduce GPU memory usage
nano .env
# Set: VLLM_GPU_MEMORY=0.85
# Set: VLLM_MAX_SEQS=8

docker compose --profile gpu restart vllm
```

#### "Could not initialize CUDA"

```bash
# Verify NVIDIA driver
nvidia-smi

# Test GPU in Docker
docker run --rm --gpus all nvidia/cuda:12.1.0-base-ubuntu22.04 nvidia-smi

# Reconfigure nvidia-container-toolkit
sudo nvidia-ctk runtime configure --runtime=docker
sudo systemctl restart docker
```

#### vLLM Container Won't Start

```bash
# Check logs
docker compose logs vllm

# Common fixes:
# 1. Must use --profile gpu
docker compose --profile gpu up -d vllm

# 2. Clear cache if model download failed
docker volume rm web-ide-agent_vllm_cache
docker compose --profile gpu up -d vllm

# 3. Use smaller model
nano .env
# Set: VLLM_MODEL=mistralai/Mistral-7B-Instruct-v0.2
```

#### Agent Can't Connect to vLLM

```bash
# Check vLLM is running
docker compose ps vllm

# Check network connectivity
docker compose exec agent ping vllm

# Check endpoint configuration
docker compose exec agent env | grep VLLM_API_BASE
# Should be: http://localhost:8000/v1 (host networking)

# Restart agent
docker compose restart agent
```

### Performance Issues

#### Slow Inference

```bash
# 1. Check GPU usage
nvidia-smi
watch -n 1 nvidia-smi

# 2. Optimize settings for your GPU
# For RTX 3060 (12GB):
VLLM_GPU_MEMORY=0.90
VLLM_MAX_SEQS=16
VLLM_MAX_LENGTH=4096

# For RTX 3080 (10GB):
VLLM_GPU_MEMORY=0.85
VLLM_MAX_SEQS=12
VLLM_MAX_LENGTH=2048
```

#### High Memory Usage

```bash
# Monitor memory
docker stats webide_vllm

# Reduce if needed
VLLM_GPU_MEMORY=0.80
VLLM_MAX_SEQS=8
```

---

## Next Steps

1. **Set up GitHub Actions**: Push code to GitHub to trigger CI/CD
2. **Configure Pre-commit**: Install hooks for automatic code quality
3. **Deploy with GPU**: Follow Option 2 for local inference
4. **Monitor Performance**: Use `nvidia-smi` and logs to optimize
5. **Test Thoroughly**: Run `./scripts/test-system.sh` and `./scripts/test-vllm.sh`

---

## Support & Resources

- **RUNBOOK.md**: Comprehensive operations guide
- **ARCHITECTURE.md**: System design and architecture
- **README.md**: Quick start guide
- **GitHub Actions Logs**: Check CI/CD pipeline status
- **Docker Logs**: `docker compose logs -f [service]`

---

**Last Updated**: November 2025
**Phase**: 8 & 9 Complete
**Status**: Ready for Deployment
