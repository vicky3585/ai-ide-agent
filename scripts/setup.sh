
#!/bin/bash
# Setup script for Web IDE Agent

set -e

echo "========================================="
echo "Web IDE Agent - Setup"
echo "========================================="
echo ""

# Check if running as root
if [ "$EUID" -eq 0 ]; then 
    echo "Please do not run as root"
    exit 1
fi

# Check prerequisites
echo "Checking prerequisites..."

if ! command -v docker &> /dev/null; then
    echo "✗ Docker not found. Please install Docker first."
    exit 1
fi

if ! command -v docker &> /dev/null || ! docker compose version &> /dev/null; then
    echo "✗ Docker Compose not found. Please install Docker Compose first."
    exit 1
fi

echo "✓ Docker and Docker Compose found"
echo ""

# Create .env if it doesn't exist
if [ ! -f .env ]; then
    echo "Creating .env from .env.example..."
    cp .env.example .env
    
    # Generate SECRET_KEY
    SECRET_KEY=$(openssl rand -hex 32)
    sed -i "s/change-this-to-a-random-secret-key-in-production/$SECRET_KEY/" .env
    
    echo "✓ .env file created"
    echo ""
    echo "⚠️  IMPORTANT: Edit .env and add your OPENAI_API_KEY"
    echo "    nano .env"
    echo ""
    read -p "Press Enter when you've added your OpenAI API key..."
else
    echo "✓ .env file already exists"
fi

# Check if OPENAI_API_KEY is set
source .env
if [ -z "$OPENAI_API_KEY" ] || [ "$OPENAI_API_KEY" = "your-openai-api-key-here" ]; then
    echo "⚠️  WARNING: OPENAI_API_KEY not set in .env"
    echo "   The system will not work without a valid OpenAI API key"
    echo ""
fi

# Build images
echo "Building Docker images..."
docker compose build

echo ""
echo "========================================="
echo "Setup Complete!"
echo "========================================="
echo ""
echo "Next steps:"
echo "1. Start services:  docker compose up -d"
echo "2. Check status:    docker compose ps"
echo "3. View logs:       docker compose logs -f"
echo "4. Run tests:       bash scripts/test-system.sh"
echo ""
echo "Access points:"
echo "- Web UI:  http://localhost:8080"
echo "- IDE:     http://localhost:8080/ide (password: $IDE_PASSWORD)"
echo "- API:     http://localhost:8080/api"
echo ""
