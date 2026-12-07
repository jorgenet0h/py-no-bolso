# Um comando: cria o venv, instala as dependências e sobe o servidor.
Set-Location $PSScriptRoot
if (-not (Test-Path .venv)) { python -m venv .venv }
.\.venv\Scripts\python.exe -m pip install -q -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env; Write-Host "Criei o .env. Coloque sua GEMINI_API_KEY nele." }
$hostAddr = if ($env:HOST) { $env:HOST } else { "127.0.0.1" }
Write-Host "Abra http://localhost:8000"
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host $hostAddr --port 8000
