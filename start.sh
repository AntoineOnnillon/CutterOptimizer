#!/bin/bash
# Start script for Cutter Optimizer

set -e

echo "🚀 Démarrage de Cutter Optimizer..."
echo ""

# Vérifications
echo "✓ Vérification Docker..."
if ! command -v docker &> /dev/null; then
    echo "❌ Docker n'est pas installé!"
    exit 1
fi

if ! command -v docker-compose &> /dev/null; then
    echo "❌ Docker Compose n'est pas installé!"
    exit 1
fi

# Démarrage
echo "✓ Démarrage des conteneurs..."
docker-compose up -d

# Attendre démarrage
sleep 5

# Vérifications health
echo ""
echo "✓ Vérification services..."

# Check backend
if curl -s http://localhost:8000/health > /dev/null; then
    echo "✅ Backend opérationnel"
else
    echo "⚠️  Backend non accessible"
fi

# Check frontend (simple check de port)
if nc -z localhost 3000 2>/dev/null; then
    echo "✅ Frontend opérationnel"
else
    echo "⚠️  Frontend non accessible"
fi

echo ""
echo "🎉 Cutter Optimizer est prêt!"
echo ""
echo "📍 Accès:"
echo "   • Frontend  : http://localhost:3000"
echo "   • API       : http://localhost:8000"
echo "   • API Docs  : http://localhost:8000/docs"
echo ""
echo "📖 Aide:"
echo "   • Logs    : docker-compose logs -f"
echo "   • Arrêt   : docker-compose down"
echo "   • Rebuild : docker-compose up --build"
echo ""
