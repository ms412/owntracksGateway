#!/bin/bash

# Build and run OwnTracks Gateway with Docker

set -e

echo "==================================="
echo "OwnTracks Gateway - Docker Builder"
echo "==================================="
echo ""

# Check if docker is installed
if ! command -v docker &> /dev/null; then
    echo "Error: Docker is not installed"
    exit 1
fi

# Check if docker-compose is installed
if ! command -v docker-compose &> /dev/null; then
    echo "Warning: docker-compose not found, will use 'docker compose' command"
    COMPOSE_CMD="docker compose"
else
    COMPOSE_CMD="docker-compose"
fi

# Menu
echo "Select an option:"
echo "1) Build and start services"
echo "2) Stop services"
echo "3) View logs"
echo "4) Rebuild (no cache)"
echo "5) Clean up (remove containers and volumes)"
echo "6) Build Docker image only"
echo ""
read -p "Enter choice [1-6]: " choice

case $choice in
    1)
        echo "Building and starting services..."
        $COMPOSE_CMD up -d --build
        echo ""
        echo "Services started successfully!"
        echo "OwnTracks Gateway: http://localhost:8083"
        echo "MQTT Broker: mqtt://localhost:1883"
        echo ""
        echo "View logs with: $COMPOSE_CMD logs -f"
        ;;
    2)
        echo "Stopping services..."
        $COMPOSE_CMD down
        echo "Services stopped."
        ;;
    3)
        echo "Showing logs (Ctrl+C to exit)..."
        $COMPOSE_CMD logs -f owntracks-gateway
        ;;
    4)
        echo "Rebuilding with no cache..."
        $COMPOSE_CMD build --no-cache
        $COMPOSE_CMD up -d
        echo "Rebuild complete!"
        ;;
    5)
        read -p "This will remove all containers and volumes. Continue? (y/N): " confirm
        if [ "$confirm" = "y" ] || [ "$confirm" = "Y" ]; then
            echo "Cleaning up..."
            $COMPOSE_CMD down -v
            docker rmi owntracks-gateway:latest 2>/dev/null || true
            echo "Cleanup complete!"
        else
            echo "Cancelled."
        fi
        ;;
    6)
        echo "Building Docker image..."
        docker build -t owntracks-gateway:latest .
        echo "Image built successfully!"
        echo "Run with: docker run -d -p 8083:8083 -v \$(pwd)/data:/app/data owntracks-gateway:latest"
        ;;
    *)
        echo "Invalid choice"
        exit 1
        ;;
esac
