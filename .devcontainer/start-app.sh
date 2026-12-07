#!/bin/sh
# GitHub Codespaces: start SQL Trainer when VS Code attaches (postAttachCommand in devcontainer.json).
# A second window / reattach must not start a second copy: when the port answers, only say where it is.
cd "$(dirname "$0")/.." || exit 1
PORT="${SQLTRAINER_SERVER_PORT:-8080}"
if python3 -c "import urllib.request,sys; urllib.request.urlopen('http://127.0.0.1:$PORT/healthz', timeout=3)" 2>/dev/null; then
    echo "SQL Trainer is already running - open the PORTS tab, port $PORT (globe icon)."
    echo "SQL Trainer uz bezi - otevrete zalozku PORTS, port $PORT (ikona zemekoule)."
    exit 0
fi
echo "SQL Trainer starts; the browser tab opens by itself (or: PORTS tab, port $PORT, globe icon)."
echo "SQL Trainer se spousti; karta v prohlizeci se otevre sama (jinak: zalozka PORTS, port $PORT, ikona zemekoule)."
echo "Stop: Ctrl+C in this terminal. Start again: ./start.sh"
exec python3 start.py --no-update
