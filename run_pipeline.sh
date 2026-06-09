#!/bin/bash
set -e
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

PY=".venv/bin/python"
[ -x "$PY" ] || PY="python"   # fallback si no hay venv

INPUT="${1:-data/raw/transacciones.csv}"

# Caso 1: dataset crudo multi-archivo (DataSet/ con Transactions/) -> estandarizar.
if [ -d "$INPUT" ] && [ -d "$INPUT/Transactions" ]; then
    echo "[run_pipeline] Dataset crudo detectado en $INPUT — estandarizando..."
    STD="data/processed/transacciones_std.parquet"
    PYTHONPATH="$SCRIPT_DIR" "$PY" -m src.prepare_dataset "$INPUT" "$STD"
    INPUT="$STD"
# Caso 2: no existe -> generar dataset sintetico de ejemplo.
elif [ ! -e "$INPUT" ]; then
    echo "[run_pipeline] Dataset no encontrado en $INPUT"
    echo "[run_pipeline] Generando dataset de ejemplo..."
    "$PY" generate_sample_data.py
fi

echo "[run_pipeline] Ejecutando pipeline con $INPUT"
PYTHONPATH="$SCRIPT_DIR" "$PY" -m src.pipeline "$INPUT"
echo "[run_pipeline] Pipeline completado."
