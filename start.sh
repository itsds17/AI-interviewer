#!/bin/bash

# AI Interviewer - Local Development Startup Script
set -e

echo "🤖 Starting AI Interviewer..."
echo ""

# ── Backend ──────────────────────────────────────────
echo "📦 Setting up backend..."
cd backend

if [ ! -d "venv" ]; then
  echo "  Creating virtual environment..."
  python3 -m venv venv
fi

source venv/bin/activate

echo "  Installing Python dependencies..."
pip install -q -r requirements.txt

if [ ! -f ".env" ]; then
  cp .env.example .env
  echo "  ⚠️  Created .env from example. Please add your OPENAI_API_KEY to backend/.env"
fi

echo "  Starting FastAPI server on :8000..."
uvicorn app.main:app --reload --port 8000 &
BACKEND_PID=$!

cd ..

# ── Frontend ─────────────────────────────────────────
echo ""
echo "🎨 Setting up frontend..."
cd frontend

if [ ! -d "node_modules" ]; then
  echo "  Installing Node dependencies..."
  npm install
fi

echo "  Starting React dev server on :3000..."
npm run dev &
FRONTEND_PID=$!

cd ..

echo ""
echo "✅ Both servers running:"
echo "   Frontend → http://localhost:3000"
echo "   Backend  → http://localhost:8000"
echo "   API Docs → http://localhost:8000/docs"
echo ""
echo "Press Ctrl+C to stop both servers."
echo ""

# Wait and cleanup
trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; echo 'Servers stopped.'" EXIT
wait
