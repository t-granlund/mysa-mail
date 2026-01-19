#!/bin/bash
# Start Mysa Mail backend and web frontend for E2E testing

echo "🧘 Starting Mysa Mail services..."

# Start backend API in background
echo "📡 Starting backend API on port 8000..."
cd "$(dirname "$0")/.."
poetry run python -m mysa_mail serve &
BACKEND_PID=$!

# Wait for backend to be ready
echo "⏳ Waiting for backend to be ready..."
sleep 3

# Start frontend in background  
echo "🌐 Starting web frontend on port 5173..."
cd web
npm run dev &
FRONTEND_PID=$!

# Wait for frontend to be ready
sleep 3

echo ""
echo "✅ Services started!"
echo "   Backend API: http://localhost:8000"
echo "   Frontend:    http://localhost:5173"
echo ""
echo "Press Ctrl+C to stop all services"

# Handle shutdown
trap "echo ''; echo '🛑 Shutting down...'; kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit 0" SIGINT SIGTERM

# Keep script running
wait
