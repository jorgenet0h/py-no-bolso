#!/usr/bin/env bash
# Um comando: cria o venv, instala as dependências e sobe o servidor.
set -e
cd "$(dirname "$0")"
PY=python3; command -v python3 >/dev/null || PY=python
[ -d .venv ] || $PY -m venv .venv
if [ -f .venv/bin/activate ]; then . .venv/bin/activate; else . .venv/Scripts/activate; fi
pip install -q -r requirements.txt
if [ ! -f .env ]; then cp .env.example .env; echo "Criei o .env. Coloque sua GEMINI_API_KEY nele."; fi
# Por segurança, só aceita conexões deste computador. Para o celular na mesma rede: HOST=0.0.0.0 ./start.sh
echo "Abra http://localhost:8000"
uvicorn app.main:app --host "${HOST:-127.0.0.1}" --port 8000
