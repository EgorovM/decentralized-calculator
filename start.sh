#!/bin/bash
# Start script for decentralized calculator

set -e

echo "🚀 Starting Decentralized Calculator..."
echo ""

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "❌ Error: Docker is not running"
    echo "Please start Docker and try again"
    exit 1
fi

# Build and start services
echo "📦 Building Docker images..."
docker-compose build

echo ""
echo "🔧 Starting services..."
docker-compose up -d

echo ""
echo "⏳ Waiting for services to be ready..."
sleep 5

# Check orchestrator health
echo "🔍 Checking orchestrator health..."
for i in {1..30}; do
    if curl -s http://localhost:8000/health > /dev/null 2>&1; then
        echo "✅ Orchestrator is ready!"
        break
    fi
    if [ $i -eq 30 ]; then
        echo "❌ Orchestrator failed to start"
        docker-compose logs orchestrator
        exit 1
    fi
    sleep 1
done

# Wait a bit for nodes to connect
sleep 3

# Show status
echo ""
echo "📊 System Status:"
curl -s http://localhost:8000/nodes | python -m json.tool

echo ""
echo "✅ System is ready!"
echo ""
echo "📖 Useful commands:"
echo "  View logs:         docker-compose logs -f"
echo "  Stop services:     docker-compose down"
echo "  Run tests:         python client.py test"
echo "  Interactive mode:  python client.py interactive"
echo ""
echo "🌐 API Documentation: http://localhost:8000/docs"
echo ""

