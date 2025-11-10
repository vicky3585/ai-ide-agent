
#!/bin/bash
# Cleanup script for Web IDE Agent

echo "========================================="
echo "Web IDE Agent - Cleanup"
echo "========================================="
echo ""

read -p "This will remove all containers, volumes, and data. Continue? (y/N) " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "Cancelled."
    exit 1
fi

echo "Stopping services..."
docker compose down

echo "Removing volumes..."
docker compose down -v

echo "Removing images..."
docker compose down --rmi all

echo "Cleaning up Docker system..."
docker system prune -f

echo ""
echo "✓ Cleanup complete"
