
#!/bin/bash
# vLLM Testing Script
# Tests vLLM service health and functionality

set -e

echo "================================"
echo "vLLM Testing Script"
echo "================================"
echo ""

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# Configuration
VLLM_HOST=${VLLM_HOST:-localhost}
VLLM_PORT=${VLLM_PORT:-8000}
AGENT_HOST=${AGENT_HOST:-localhost}
AGENT_PORT=${AGENT_PORT:-8001}

echo -e "${BLUE}Configuration:${NC}"
echo "  vLLM: http://${VLLM_HOST}:${VLLM_PORT}"
echo "  Agent: http://${AGENT_HOST}:${AGENT_PORT}"
echo ""

# Test 1: vLLM Health
echo -e "${YELLOW}Test 1: vLLM Health Check${NC}"
if curl -f -s "http://${VLLM_HOST}:${VLLM_PORT}/health" > /dev/null 2>&1; then
    echo -e "${GREEN}✅ vLLM health endpoint responding${NC}"
else
    echo -e "${RED}❌ vLLM health check failed${NC}"
    echo "   Make sure vLLM is running: docker compose --profile gpu up -d vllm"
    exit 1
fi

# Test 2: vLLM Models Endpoint
echo -e "${YELLOW}Test 2: vLLM Models Endpoint${NC}"
MODELS=$(curl -s "http://${VLLM_HOST}:${VLLM_PORT}/v1/models")
if echo "$MODELS" | grep -q "data"; then
    echo -e "${GREEN}✅ vLLM models endpoint working${NC}"
    echo "   Available models:"
    echo "$MODELS" | python3 -m json.tool 2>/dev/null | grep -A 2 '"id"' || echo "$MODELS"
else
    echo -e "${RED}❌ vLLM models endpoint failed${NC}"
fi

# Test 3: Agent vLLM Health
echo -e "${YELLOW}Test 3: Agent vLLM Health Check${NC}"
AGENT_VLLM_HEALTH=$(curl -s "http://${AGENT_HOST}:${AGENT_PORT}/health/vllm")
if echo "$AGENT_VLLM_HEALTH" | grep -q "available.*true"; then
    echo -e "${GREEN}✅ Agent can see vLLM${NC}"
    echo "$AGENT_VLLM_HEALTH" | python3 -m json.tool 2>/dev/null || echo "$AGENT_VLLM_HEALTH"
else
    echo -e "${YELLOW}⚠️  Agent cannot see vLLM (might be expected if routing policy is CLOUD_ONLY)${NC}"
    echo "$AGENT_VLLM_HEALTH" | python3 -m json.tool 2>/dev/null || echo "$AGENT_VLLM_HEALTH"
fi

# Test 4: Simple Inference Test
echo -e "${YELLOW}Test 4: Simple Inference Test${NC}"
echo "Prompt: Write a Python function to add two numbers"
INFERENCE_RESULT=$(curl -s -X POST "http://${VLLM_HOST}:${VLLM_PORT}/v1/chat/completions" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "deepseek-ai/deepseek-coder-6.7b-instruct",
    "messages": [{"role": "user", "content": "Write a Python function to add two numbers"}],
    "max_tokens": 100,
    "temperature": 0.7
  }' 2>&1)

if echo "$INFERENCE_RESULT" | grep -q "choices"; then
    echo -e "${GREEN}✅ Inference successful${NC}"
    echo "Response:"
    echo "$INFERENCE_RESULT" | python3 -c "
import sys, json
try:
    data = json.load(sys.stdin)
    print(data['choices'][0]['message']['content'])
except:
    print('Could not parse response')
" || echo "$INFERENCE_RESULT"
else
    echo -e "${RED}❌ Inference failed${NC}"
    echo "Error: $INFERENCE_RESULT"
fi

# Test 5: Agent Inference Test
echo -e "${YELLOW}Test 5: Agent Inference Test (via Agent Service)${NC}"
AGENT_TEST=$(curl -s -X POST "http://${AGENT_HOST}:${AGENT_PORT}/test/vllm?prompt=Write%20hello%20world%20in%20Python")
if echo "$AGENT_TEST" | grep -q "success\|response"; then
    echo -e "${GREEN}✅ Agent inference successful${NC}"
    echo "$AGENT_TEST" | python3 -m json.tool 2>/dev/null || echo "$AGENT_TEST"
else
    echo -e "${RED}❌ Agent inference failed${NC}"
    echo "$AGENT_TEST"
fi

# Test 6: GPU Usage Check
echo -e "${YELLOW}Test 6: GPU Usage Check${NC}"
if command -v nvidia-smi &> /dev/null; then
    echo -e "${GREEN}NVIDIA GPU detected:${NC}"
    nvidia-smi --query-gpu=gpu_name,memory.used,memory.total --format=csv,noheader
    
    # Check if vLLM is using GPU
    VLLM_PIDS=$(docker inspect webide_vllm 2>/dev/null | grep -oP '"Pid":\s*\K\d+' || echo "")
    if [ -n "$VLLM_PIDS" ]; then
        echo -e "${GREEN}vLLM container GPU usage:${NC}"
        nvidia-smi | grep -A 10 "Processes:" | grep python || echo "No GPU processes found for vLLM"
    fi
else
    echo -e "${YELLOW}⚠️  nvidia-smi not found (GPU might not be available)${NC}"
fi

echo ""
echo "================================"
echo -e "${GREEN}Testing Complete!${NC}"
echo "================================"
echo ""
echo "Summary:"
echo "  - vLLM service is $(echo $MODELS | grep -q data && echo 'running' || echo 'not running')"
echo "  - Agent integration is $(echo $AGENT_VLLM_HEALTH | grep -q 'available.*true' && echo 'working' || echo 'not working')"
echo "  - Inference is $(echo $INFERENCE_RESULT | grep -q choices && echo 'working' || echo 'not working')"
echo ""
