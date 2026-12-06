#!/usr/bin/env bash
# Usage: ./run.sh [setup|models|data|train|eval|app|test]
set -e
export PYTHONPATH=src
PY=.venv/bin/python
[ -f .venv/Scripts/python.exe ] && PY=.venv/Scripts/python.exe
case "${1:-app}" in
  setup) python3 -m venv .venv; $PY -m pip install --upgrade pip
         $PY -m pip install torch==2.14.1 --index-url https://download.pytorch.org/whl/cpu
         $PY -m pip install -r requirements.txt ;;
  models) $PY -m scamshield.download_models ;;
  data)  $PY -m scamshield.data.build_dataset; $PY -m scamshield.data.validate ;;
  train) $PY -m scamshield.models.baseline; $PY -m scamshield.models.train_transformer ;;
  eval)  $PY -m scamshield.evaluate ;;
  app)   $PY -m scamshield.api.serve ;;
  test)  $PY -m pytest -q tests ;;
  *) echo "unknown target" ;;
esac
