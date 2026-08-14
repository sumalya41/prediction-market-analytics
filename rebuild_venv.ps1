$ErrorActionPreference = 'Stop'
Get-Process python,py -ErrorAction SilentlyContinue | Stop-Process -Force
Set-Location 'C:\Users\CHANDI\9.9.Poly\prediction-market-analytics'
if (Test-Path '.\.venv') {
    attrib -R -H -S '.\.venv\*' /S /D | Out-Null
    Remove-Item -Recurse -Force '.\.venv'
}
py -3.13 -m venv '.\.venv'
& '.\.venv\Scripts\python.exe' -V
& '.\.venv\Scripts\python.exe' -m pip install --upgrade pip setuptools wheel
& '.\.venv\Scripts\python.exe' -m pip install -r requirements.txt
& '.\.venv\Scripts\python.exe' -c "import pandas, numpy, duckdb, requests, dotenv; print('ok', pandas.__version__, numpy.__version__, duckdb.__version__)"
& '.\.venv\Scripts\python.exe' -c "import sys; sys.path.insert(0, '.'); from scripts.ingest_api_stagewise import ingest_stagewise; from pathlib import Path; counts = ingest_stagewise(stage='all', limit=1, replace_platform=True, export_parquet=True, output_dir=Path('data/outputs/parquet'), include_onchain=False); print('counts=', counts)"
