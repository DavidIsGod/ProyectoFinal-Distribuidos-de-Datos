#!/bin/bash
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"
echo "[run_app] Iniciando dashboard en http://localhost:8501"
.venv/bin/streamlit run app.py --server.port 8501
