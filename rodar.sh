#!/bin/bash
set -u
AQUI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SHOWCASE="${JEV_SHOWCASE:-$HOME/Documentos/Jev Showcase · 4 apps · prompts e código-fonte (24-09-2026)/2 · Código-fonte (para devs)/jev-showcase}"
[ -n "${TYPESAFE_API_KEY:-}" ] || { echo "Falta a chave do Jev: export TYPESAFE_API_KEY=..."; exit 1; }
[ -f "$SHOWCASE/apps/estudio/server.mjs" ] || { echo "Não achei o Jev Showcase em: $SHOWCASE"; exit 1; }

PY="$AQUI/../yolo_jev/.venv/bin/python"; [ -x "$PY" ] || PY=python3
"$PY" "$AQUI/gateway.py" &
GATEWAY=$!
trap 'kill $GATEWAY 2>/dev/null' EXIT
sleep 1
JEV_GATEWAY_URL=http://127.0.0.1:8787 LOCAL_LLM_URL=http://127.0.0.1:8787/v1 LOCAL_LLM_MODEL=groq \
LOCAL_LLM_LABEL="Qwen na Groq" DATA_DIR="$AQUI/dados" PORT=4116 node "$SHOWCASE/apps/estudio/server.mjs"
