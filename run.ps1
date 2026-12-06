# Usage: .\run.ps1 [setup|models|data|train|eval|app|test]
param([string]$Target = "app")
$ErrorActionPreference = "Stop"
$py = ".\.venv\Scripts\python.exe"
$env:PYTHONPATH = "src"
switch ($Target) {
  "setup" { python -m venv .venv; & $py -m pip install --upgrade pip
            & $py -m pip install torch==2.14.1 --index-url https://download.pytorch.org/whl/cpu
            & $py -m pip install -r requirements.txt }
  "models" { & $py -m scamshield.download_models }
  "data"  { & $py -m scamshield.data.build_dataset; & $py -m scamshield.data.validate }
  "train" { & $py -m scamshield.models.baseline; & $py -m scamshield.models.train_transformer }
  "eval"  { & $py -m scamshield.evaluate }
  "app"   { & $py -m scamshield.api.serve }
  "test"  { & $py -m pytest -q tests }
  default { Write-Host "unknown target $Target" }
}
