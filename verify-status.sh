#!/bin/bash

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color
BOLD='\033[1m'

# Function to print section headers
print_header() {
    echo -e "\n${BOLD}${BLUE}═══════════════════════════════════════════════════════════${NC}"
    echo -e "${BOLD}${BLUE}  $1${NC}"
    echo -e "${BOLD}${BLUE}═══════════════════════════════════════════════════════════${NC}\n"
}

# Function to print status
print_status() {
    local status=$1
    local message=$2
    if [ "$status" = "OK" ]; then
        echo -e "${GREEN}✓${NC} $message"
    elif [ "$status" = "WARN" ]; then
        echo -e "${YELLOW}⚠${NC} $message"
    else
        echo -e "${RED}✗${NC} $message"
    fi
}

# Change to project directory
cd /home/ubuntu/web-ide-agent

# Initialize counters
total_checks=0
passed_checks=0
failed_checks=0

echo -e "${BOLD}${BLUE}"
echo "╔═══════════════════════════════════════════════════════════╗"
echo "║     WEB-BASED IDE SYSTEM - STATUS VERIFICATION           ║"
echo "╚═══════════════════════════════════════════════════════════╝"
echo -e "${NC}"
echo "Timestamp: $(date)"
echo "Location: /home/ubuntu/web-ide-agent"

# 1. Check Docker Compose Services
print_header "1. Docker Compose Services Status"
((total_checks++))

if ! command -v docker &> /dev/null; then
    print_status "ERROR" "Docker is not installed"
    ((failed_checks++))
else
    if docker compose ps --format json &> /dev/null; then
        echo "Service Status:"
        echo "─────────────────────────────────────────────────────────"
        docker compose ps --format "table {{.Service}}\t{{.State}}\t{{.Status}}\t{{.Ports}}"
        echo ""
        
        # Check if all services are running
        running_services=$(docker compose ps --filter "status=running" --format json 2>/dev/null | jq -s 'length' 2>/dev/null || echo "0")
        total_services=$(docker compose ps --format json 2>/dev/null | jq -s 'length' 2>/dev/null || echo "0")
        
        if [ "$running_services" -eq "$total_services" ] && [ "$total_services" -gt 0 ]; then
            print_status "OK" "All $total_services services are running"
            ((passed_checks++))
        elif [ "$total_services" -gt 0 ]; then
            print_status "WARN" "$running_services/$total_services services are running"
            ((failed_checks++))
        else
            print_status "ERROR" "No services found or Docker Compose is not running"
            ((failed_checks++))
        fi
    else
        print_status "ERROR" "Cannot access Docker Compose (services not started or no docker-compose.yml found)"
        ((failed_checks++))
    fi
fi

# 2. Check Health Endpoints
print_header "2. API Health Endpoints"

# Main health endpoint
((total_checks++))
echo "Testing: http://localhost:8080/api/healthz"
health_response=$(curl -s -w "\n%{http_code}" http://localhost:8080/api/healthz 2>/dev/null)
health_code=$(echo "$health_response" | tail -n1)
health_body=$(echo "$health_response" | head -n-1)

if [ "$health_code" = "200" ]; then
    print_status "OK" "Main health endpoint responding (HTTP $health_code)"
    echo "   Response: $health_body"
    ((passed_checks++))
else
    print_status "ERROR" "Main health endpoint failed (HTTP $health_code)"
    ((failed_checks++))
fi
echo ""

# Database health endpoint
((total_checks++))
echo "Testing: http://localhost:8080/api/health/db"
db_response=$(curl -s -w "\n%{http_code}" http://localhost:8080/api/health/db 2>/dev/null)
db_code=$(echo "$db_response" | tail -n1)
db_body=$(echo "$db_response" | head -n-1)

if [ "$db_code" = "200" ]; then
    print_status "OK" "Database health endpoint responding (HTTP $db_code)"
    echo "   Response: $db_body"
    ((passed_checks++))
else
    print_status "ERROR" "Database health endpoint failed (HTTP $db_code)"
    ((failed_checks++))
fi
echo ""

# Redis health endpoint
((total_checks++))
echo "Testing: http://localhost:8080/api/health/redis"
redis_response=$(curl -s -w "\n%{http_code}" http://localhost:8080/api/health/redis 2>/dev/null)
redis_code=$(echo "$redis_response" | tail -n1)
redis_body=$(echo "$redis_response" | head -n-1)

if [ "$redis_code" = "200" ]; then
    print_status "OK" "Redis health endpoint responding (HTTP $redis_code)"
    echo "   Response: $redis_body"
    ((passed_checks++))
else
    print_status "ERROR" "Redis health endpoint failed (HTTP $redis_code)"
    ((failed_checks++))
fi

# 3. Check Web UI
print_header "3. Web UI Accessibility"
((total_checks++))
echo "Testing: http://localhost:8080/"
ui_response=$(curl -s -w "\n%{http_code}" http://localhost:8080/ 2>/dev/null)
ui_code=$(echo "$ui_response" | tail -n1)

if [ "$ui_code" = "200" ]; then
    print_status "OK" "Web UI is accessible (HTTP $ui_code)"
    ((passed_checks++))
else
    print_status "ERROR" "Web UI is not accessible (HTTP $ui_code)"
    ((failed_checks++))
fi

# 4. Check IDE
print_header "4. IDE Accessibility"
((total_checks++))
echo "Testing: http://localhost:8080/ide"
ide_response=$(curl -s -w "\n%{http_code}" http://localhost:8080/ide 2>/dev/null)
ide_code=$(echo "$ide_response" | tail -n1)

if [ "$ide_code" = "200" ] || [ "$ide_code" = "302" ]; then
    print_status "OK" "IDE is accessible (HTTP $ide_code)"
    ((passed_checks++))
else
    print_status "ERROR" "IDE is not accessible (HTTP $ide_code)"
    ((failed_checks++))
fi

# Summary
print_header "Summary"
echo -e "Total Checks:  ${BOLD}$total_checks${NC}"
echo -e "Passed:        ${GREEN}${BOLD}$passed_checks${NC}"
echo -e "Failed:        ${RED}${BOLD}$failed_checks${NC}"
echo ""

# Overall Status
if [ "$failed_checks" -eq 0 ]; then
    echo -e "${BOLD}${GREEN}╔═══════════════════════════════════════════════════════════╗${NC}"
    echo -e "${BOLD}${GREEN}║                  ✓ SYSTEM IS WORKING                      ║${NC}"
    echo -e "${BOLD}${GREEN}╚═══════════════════════════════════════════════════════════╝${NC}"
    echo ""
    echo -e "${GREEN}All systems operational!${NC}"
    echo ""
    echo "Access URLs:"
    echo "  • Web UI:  http://localhost:8080"
    echo "  • IDE:     http://localhost:8080/ide"
    echo "  • API:     http://localhost:8080/api/docs"
    exit 0
elif [ "$passed_checks" -gt 0 ]; then
    echo -e "${BOLD}${YELLOW}╔═══════════════════════════════════════════════════════════╗${NC}"
    echo -e "${BOLD}${YELLOW}║                  ⚠ ISSUES FOUND                          ║${NC}"
    echo -e "${BOLD}${YELLOW}╚═══════════════════════════════════════════════════════════╝${NC}"
    echo ""
    echo -e "${YELLOW}Some services are not working properly.${NC}"
    echo "Check the errors above for details."
    exit 1
else
    echo -e "${BOLD}${RED}╔═══════════════════════════════════════════════════════════╗${NC}"
    echo -e "${BOLD}${RED}║                  ✗ SYSTEM NOT RUNNING                     ║${NC}"
    echo -e "${BOLD}${RED}╚═══════════════════════════════════════════════════════════╝${NC}"
    echo ""
    echo -e "${RED}The system appears to be down.${NC}"
    echo ""
    echo "To start the system, run:"
    echo "  cd /home/ubuntu/web-ide-agent"
    echo "  docker compose up -d"
    exit 2
fi
