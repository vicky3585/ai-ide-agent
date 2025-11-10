
#!/bin/bash
# Test script to verify Web IDE Agent system is working

set -e

BASE_URL="http://localhost:8080"
API_URL="$BASE_URL/api"

echo "========================================="
echo "Web IDE Agent System Test"
echo "========================================="
echo ""

# Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Test counter
TESTS_PASSED=0
TESTS_FAILED=0

test_endpoint() {
    local name="$1"
    local url="$2"
    local expected_code="${3:-200}"
    
    echo -n "Testing $name... "
    
    response_code=$(curl -s -o /dev/null -w "%{http_code}" "$url" || echo "000")
    
    if [ "$response_code" = "$expected_code" ]; then
        echo -e "${GREEN}✓ PASS${NC} (HTTP $response_code)"
        ((TESTS_PASSED++))
        return 0
    else
        echo -e "${RED}✗ FAIL${NC} (Expected HTTP $expected_code, got $response_code)"
        ((TESTS_FAILED++))
        return 1
    fi
}

echo "1. Health Checks"
echo "----------------"
test_endpoint "API Health" "$API_URL/healthz"
test_endpoint "Database Health" "$API_URL/health/db"
test_endpoint "Redis Health" "$API_URL/health/redis"
echo ""

echo "2. Authentication"
echo "----------------"

# Generate random username
RANDOM_USER="testuser_$(date +%s)"
EMAIL="${RANDOM_USER}@example.com"
PASSWORD="testpass123"

echo -n "Registering user... "
REGISTER_RESPONSE=$(curl -s -X POST "$API_URL/auth/register" \
    -H "Content-Type: application/json" \
    -d "{\"email\":\"$EMAIL\",\"username\":\"$RANDOM_USER\",\"password\":\"$PASSWORD\"}" \
    -w "\n%{http_code}")

REGISTER_CODE=$(echo "$REGISTER_RESPONSE" | tail -1)
if [ "$REGISTER_CODE" = "200" ]; then
    echo -e "${GREEN}✓ PASS${NC}"
    ((TESTS_PASSED++))
else
    echo -e "${RED}✗ FAIL${NC} (HTTP $REGISTER_CODE)"
    ((TESTS_FAILED++))
fi

echo -n "Login... "
LOGIN_RESPONSE=$(curl -s -X POST "$API_URL/auth/login" \
    -H "Content-Type: application/x-www-form-urlencoded" \
    -d "username=$RANDOM_USER&password=$PASSWORD")

TOKEN=$(echo "$LOGIN_RESPONSE" | grep -o '"access_token":"[^"]*"' | cut -d'"' -f4)

if [ -n "$TOKEN" ]; then
    echo -e "${GREEN}✓ PASS${NC}"
    ((TESTS_PASSED++))
else
    echo -e "${RED}✗ FAIL${NC} (No token received)"
    ((TESTS_FAILED++))
fi

echo -n "Get user info... "
ME_RESPONSE=$(curl -s -X GET "$API_URL/auth/me" \
    -H "Authorization: Bearer $TOKEN" \
    -w "\n%{http_code}")

ME_CODE=$(echo "$ME_RESPONSE" | tail -1)
if [ "$ME_CODE" = "200" ]; then
    echo -e "${GREEN}✓ PASS${NC}"
    ((TESTS_PASSED++))
else
    echo -e "${RED}✗ FAIL${NC} (HTTP $ME_CODE)"
    ((TESTS_FAILED++))
fi
echo ""

echo "3. Agent Service"
echo "----------------"

if [ -n "$TOKEN" ]; then
    echo -n "Submit agent task... "
    AGENT_RESPONSE=$(curl -s -X POST "$API_URL/agent/run" \
        -H "Authorization: Bearer $TOKEN" \
        -H "Content-Type: application/json" \
        -d '{"task":"Create a simple Python hello world script"}' \
        -w "\n%{http_code}")
    
    AGENT_CODE=$(echo "$AGENT_RESPONSE" | tail -1)
    if [ "$AGENT_CODE" = "200" ]; then
        echo -e "${GREEN}✓ PASS${NC}"
        ((TESTS_PASSED++))
        
        RUN_ID=$(echo "$AGENT_RESPONSE" | grep -o '"run_id":"[^"]*"' | cut -d'"' -f4)
        if [ -n "$RUN_ID" ]; then
            echo "   Run ID: $RUN_ID"
        fi
    else
        echo -e "${RED}✗ FAIL${NC} (HTTP $AGENT_CODE)"
        ((TESTS_FAILED++))
    fi
else
    echo -e "${YELLOW}SKIP${NC} (No authentication token)"
fi
echo ""

echo "4. Service Connectivity"
echo "----------------------"
echo -n "Checking Docker containers... "
RUNNING_CONTAINERS=$(docker compose ps --services --filter "status=running" | wc -l)
TOTAL_CONTAINERS=$(docker compose ps --services | wc -l)

if [ "$RUNNING_CONTAINERS" -ge 6 ]; then
    echo -e "${GREEN}✓ PASS${NC} ($RUNNING_CONTAINERS/$TOTAL_CONTAINERS running)"
    ((TESTS_PASSED++))
else
    echo -e "${RED}✗ FAIL${NC} (Only $RUNNING_CONTAINERS/$TOTAL_CONTAINERS running)"
    ((TESTS_FAILED++))
fi
echo ""

echo "========================================="
echo "Test Summary"
echo "========================================="
echo -e "Passed: ${GREEN}$TESTS_PASSED${NC}"
echo -e "Failed: ${RED}$TESTS_FAILED${NC}"
echo "Total: $((TESTS_PASSED + TESTS_FAILED))"
echo ""

if [ $TESTS_FAILED -eq 0 ]; then
    echo -e "${GREEN}All tests passed! ✓${NC}"
    exit 0
else
    echo -e "${RED}Some tests failed ✗${NC}"
    exit 1
fi
