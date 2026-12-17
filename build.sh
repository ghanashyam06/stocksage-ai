#!/usr/bin/env bash
# Render build script — runs from the repo root
# Step 1: build the React frontend
# Step 2: install Python backend dependencies

set -e   # exit on any error

echo "=== StockSage AI — Build Script ==="
echo "Working dir: $(pwd)"

# ── 1. Install Node.js if not available ──────────────────────────────────────
if ! command -v node &> /dev/null; then
  echo "Node.js not found, installing via NodeSource..."
  curl -fsSL https://deb.nodesource.com/setup_20.x | bash -
  apt-get install -y nodejs
fi
echo "Node: $(node --version)   npm: $(npm --version)"

# ── 2. Build React frontend ───────────────────────────────────────────────────
echo ""
echo "--- Building React frontend ---"
cd frontend
npm install --legacy-peer-deps
npm run build
echo "Frontend built → frontend/dist ($(ls dist/assets | wc -l) assets)"
cd ..

# ── 3. Install Python dependencies ───────────────────────────────────────────
echo ""
echo "--- Installing Python dependencies ---"
pip install --upgrade pip
pip install -r backend/requirements.txt

echo ""
echo "=== Build complete ==="
