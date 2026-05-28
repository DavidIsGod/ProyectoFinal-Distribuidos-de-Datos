#!/bin/bash
set -e
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

INPUT="${1:-data/raw/transacciones.csv}"

if [ ! -f "$INPUT" ]; then
    echo "[run_pipeline] Dataset no encontrado en $INPUT"
    echo "[run_pipeline] Generando dataset de ejemplo..."
    .venv/bin/python generate_sample_data.py
fi

echo "[run_pipeline] Ejecutando pipeline con $INPUT"
PYTHONPATH="$SCRIPT_DIR" .venv/bin/python -m src.pipeline "$INPUT"
echo "[run_pipeline] Pipeline completado."
