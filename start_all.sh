#!/usr/bin/env bash
cd "$(dirname "$0")"
( cd internhub_backend && { [ -d node_modules ] || npm install; } && node src/server.js ) &
( cd backend && pip install -r requirements.txt && python proxy_8080.py & python app.py )
