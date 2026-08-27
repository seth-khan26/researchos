#!/usr/bin/env bash
set -e

echo "=== ResearchOS Setup ==="

# 1. Start infrastructure
echo "Starting PostgreSQL + Redis..."
docker compose up -d
sleep 3

# 2. Backend
echo "Setting up backend..."
cd backend
if [ ! -d ".venv" ]; then
  python3 -m venv .venv
fi
source .venv/bin/activate
pip install -q -r requirements.txt

echo "Starting FastAPI..."
uvicorn main:app --reload --port 8001 &
BACKEND_PID=$!
echo "Backend PID: $BACKEND_PID"

cd ..

# 3. Frontend
echo "Setting up frontend..."
cd frontend
if [ ! -d "node_modules" ]; then
  npm install
fi
echo "Starting Next.js..."
npm run dev -- --port 3001 &
FRONTEND_PID=$!
echo "Frontend PID: $FRONTEND_PID"

cd ..

echo ""
echo "=== ResearchOS running ==="
echo "  Frontend: http://localhost:3001"
echo "  Backend:  http://localhost:8001"
echo "  API docs: http://localhost:8001/docs"
echo ""
echo "Press Ctrl+C to stop all services"

trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; docker compose down" EXIT
wait
