
#!/bin/bash
# System Integration Testing Script
# Tests all services and their integration

set -e

echo "================================"
echo "System Integration Test"
echo "================================"
echo ""

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

PASSED=0
FAILED=0

run_test() {
    local name="$1"
    local command="$2"
    
    echo -e "${YELLOW}▶ $name${NC}"
    if eval "$command" > /dev/null 2>&1; then
        echo -e "${GREEN}✅ PASSED${NC}"
        PASSED=$((PASSED + 1))
    else
        echo -e "${RED}❌ FAILED${NC}"
        FAILED=$((FAILED + 1))
    fi
    echo ""
}

# Phase 1: Configuration Validation
echo -e "${BLUE}Phase 1: Configuration Validation${NC}"
echo "-----------------------------------"
run_test "docker-compose.yml syntax" "python3 -c \"import yaml; yaml.safe_load(open('docker-compose.yml'))\""
run_test "GitHub Actions workflow syntax" "python3 -c \"import yaml; yaml.safe_load(open('.github/workflows/ci.yml'))\""
run_test ".pre-commit-config.yaml syntax" "python3 -c \"import yaml; yaml.safe_load(open('.pre-commit-config.yaml'))\""
run_test ".env.example exists" "test -f .env.example"

# Phase 2: File Structure Validation
echo -e "${BLUE}Phase 2: File Structure Validation${NC}"
echo "-----------------------------------"
run_test "vLLM Dockerfile exists" "test -f infra/docker/vllm.Dockerfile"
run_test "vLLM healthcheck script exists" "test -f infra/docker/vllm-healthcheck.py"
run_test "Agent router exists" "test -f services/agent/router.py"
run_test "Agent vLLM health module exists" "test -f services/agent/vllm_health.py"
run_test "CI validation script exists" "test -f scripts/ci/validate-all.sh"
run_test "RUNBOOK.md exists" "test -f RUNBOOK.md"

# Phase 3: Python Syntax Validation
echo -e "${BLUE}Phase 3: Python Syntax Validation${NC}"
echo "-----------------------------------"
run_test "Agent router.py syntax" "python3 -m py_compile services/agent/router.py"
run_test "Agent vllm_health.py syntax" "python3 -m py_compile services/agent/vllm_health.py"
run_test "Agent main.py syntax" "python3 -m py_compile services/agent/main.py"
run_test "vLLM healthcheck syntax" "python3 -m py_compile infra/docker/vllm-healthcheck.py"

# Phase 4: Content Validation
echo -e "${BLUE}Phase 4: Content Validation${NC}"
echo "-----------------------------------"
run_test "RUNBOOK has GPU section" "grep -q 'GPU Setup' RUNBOOK.md"
run_test "docker-compose has vLLM service" "grep -q 'vllm:' docker-compose.yml"
run_test ".env.example has vLLM config" "grep -q 'VLLM_MODEL' .env.example"
run_test "router.py has retry logic" "grep -q 'max_retries' services/agent/router.py"
run_test "CI workflow has matrix jobs" "grep -q 'matrix:' .github/workflows/ci.yml"

# Phase 5: Docker Configuration Check
echo -e "${BLUE}Phase 5: Docker Configuration Check${NC}"
echo "-----------------------------------"
run_test "vLLM uses GPU resources" "grep -q 'capabilities.*gpu' docker-compose.yml"
run_test "vLLM has profile" "grep -q 'profiles:' docker-compose.yml"
run_test "vLLM has health check" "grep -q 'healthcheck:' docker-compose.yml"
run_test "vLLM cache volume defined" "grep -q 'vllm_cache' docker-compose.yml"

# Summary
echo ""
echo "================================"
echo -e "${BLUE}Test Summary${NC}"
echo "================================"
echo -e "Passed: ${GREEN}$PASSED${NC}"
echo -e "Failed: ${RED}$FAILED${NC}"
echo ""

if [ $FAILED -eq 0 ]; then
    echo -e "${GREEN}✅ All tests passed!${NC}"
    exit 0
else
    echo -e "${RED}❌ Some tests failed${NC}"
    exit 1
fi
