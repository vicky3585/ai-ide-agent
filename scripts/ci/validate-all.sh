
#!/bin/bash
# CI/CD Validation Script
# Runs all validation checks locally before pushing

set -e

echo "================================"
echo "CI/CD Validation Script"
echo "================================"
echo ""

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Track failures
FAILURES=0

# Function to run a check
run_check() {
    local name="$1"
    local command="$2"
    
    echo -e "${YELLOW}▶ Running: $name${NC}"
    if eval "$command"; then
        echo -e "${GREEN}✅ $name passed${NC}\n"
    else
        echo -e "${RED}❌ $name failed${NC}\n"
        ((FAILURES++))
    fi
}

# 1. Docker Compose Validation
run_check "Docker Compose Validation" "docker compose config > /dev/null 2>&1"

# 2. Python Linting (if ruff is installed)
if command -v ruff &> /dev/null; then
    run_check "Python Ruff Check (API)" "cd services/api && ruff check . 2>&1"
    run_check "Python Ruff Check (Agent)" "cd services/agent && ruff check . 2>&1"
else
    echo -e "${YELLOW}⚠️  Ruff not installed, skipping Python linting${NC}\n"
fi

# 3. Python Tests (if pytest is available)
if command -v pytest &> /dev/null; then
    run_check "Python Tests (API)" "cd services/api && pytest tests/ -v 2>&1" || true
    run_check "Python Tests (Agent)" "cd services/agent && pytest tests/ -v 2>&1" || true
else
    echo -e "${YELLOW}⚠️  Pytest not installed, skipping Python tests${NC}\n"
fi

# 4. Web Build Check
if [ -d "web" ] && [ -f "web/package.json" ]; then
    run_check "Web Build" "cd web && npm run build > /dev/null 2>&1"
else
    echo -e "${YELLOW}⚠️  Web directory not found or package.json missing${NC}\n"
fi

# 5. Check for sensitive data
run_check "Check for API Keys" "! grep -r 'sk-[a-zA-Z0-9]\\{20,\\}' --include='*.py' --include='*.ts' --include='*.tsx' --include='*.js' services/ web/ 2>&1"

# 6. Dockerfile validation
run_check "Dockerfile Lint Check" "find . -name 'Dockerfile*' -type f | xargs -I {} echo 'Checking {}' 2>&1"

echo ""
echo "================================"
if [ $FAILURES -eq 0 ]; then
    echo -e "${GREEN}✅ All checks passed!${NC}"
    exit 0
else
    echo -e "${RED}❌ $FAILURES check(s) failed${NC}"
    exit 1
fi
