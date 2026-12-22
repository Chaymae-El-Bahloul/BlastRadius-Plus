#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

echo "===== DEMARRAGE BLASTRADIUS+ ====="

echo "[1/4] Démarrage HDFS et Spark..."
sudo docker start namenode datanode1 datanode2 tp4-spark >/dev/null
sleep 8

echo "[2/4] Démarrage API..."
if ! curl -fsS http://127.0.0.1:8001/health >/dev/null 2>&1; then
    nohup env BLASTRADIUS_DATA=data/processed_v2 PYTHONPATH=src \
      "$ROOT/.venv/bin/python" -m uvicorn blastradius.api.main:app \
      --host 127.0.0.1 --port 8001 \
      > /tmp/blastradius-api.log 2>&1 </dev/null &
fi

echo "[3/4] Démarrage frontend..."
if ! curl -fsS http://127.0.0.1:5174/ >/dev/null 2>&1; then
    cd "$ROOT/frontend"
    nohup env PATH="/usr/bin:/bin" /usr/bin/npm run dev -- \
      --host 0.0.0.0 --port 5174 --strictPort \
      > /tmp/blastradius-frontend.log 2>&1 </dev/null &
    cd "$ROOT"
fi

echo "[4/4] Démarrage dashboard statique..."
if ! curl -fsS http://127.0.0.1:8000/ >/dev/null 2>&1; then
    nohup python3 -m http.server 8000 \
      --bind 0.0.0.0 --directory "$ROOT/docs/dashboard" \
      > /tmp/blastradius-dashboard.log 2>&1 </dev/null &
fi

sleep 3

echo ""
echo "===== ETAT DES SERVICES ====="
curl -s -o /dev/null -w "API : HTTP %{http_code}\n" http://127.0.0.1:8001/health
curl -s -o /dev/null -w "Frontend : HTTP %{http_code}\n" http://127.0.0.1:5174/
curl -s -o /dev/null -w "Dashboard : HTTP %{http_code}\n" http://127.0.0.1:8000/
echo ""
echo "Interface : http://localhost:5174"
echo "API docs  : http://localhost:8001/docs"
echo "HDFS UI   : http://localhost:9870"
echo "Dashboard : http://localhost:8000"
