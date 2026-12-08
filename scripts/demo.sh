#!/bin/bash
# Live demo: set up the pipeline, warm up the models, then answer questions typed at a prompt.
#
# AI-assisted: written with Claude Code (Anthropic); reviewed by the team.
#
# Run from anywhere:   scripts/demo.sh [--model bge|minilm] [-k 5]
#
# Setup (before the "Ask" prompt appears):
#   1. checks the project venv, the built database and the search index for the model
#   2. starts Ollama if it is not already running, and checks the answer model is pulled
#   3. loads the answer model and keeps it in memory for 2 hours (Ollama otherwise
#      unloads it after 5 idle minutes, which would make the first live answer slow)
#   4. runs one warm-up question, then clears the screen
#
# At the prompt: type a question and press Enter. Commands:
#   :echo   toggle echo mode (shows sources and the prompt, calls no model: the fallback
#           if Ollama misbehaves)
#   :clear  clear the screen      :q  quit (also Ctrl-D)

set -u

MODEL=bge
K=5
while [ $# -gt 0 ]; do
  case "$1" in
    --model) MODEL="$2"; shift 2 ;;
    -k)      K="$2"; shift 2 ;;
    -h|--help) sed -n '2,19p' "$0"; exit 0 ;;
    *) echo "unknown option: $1 (see --help)"; exit 2 ;;
  esac
done

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PY="$ROOT/.venv/bin/python"
LLM="qwen2.5:7b-instruct"
OLLAMA_URL="http://localhost:11434"

export LLM_BASE_URL="$OLLAMA_URL/v1"
export LLM_API_KEY=ollama
export LLM_MODEL="$LLM"
export PYTHONUNBUFFERED=1 HF_HUB_DISABLE_PROGRESS_BARS=1 TRANSFORMERS_VERBOSITY=error

ok()   { printf '  \033[32m✓\033[0m %s\n' "$1"; }
fail() { printf '  \033[31m✗\033[0m %s\n' "$1"; exit 1; }

cd "$ROOT" || exit 1
echo "Preparing the live demo (embedding model: $MODEL, top $K passages)"

# 1. Project files
[ -x "$PY" ] || fail "no project venv at .venv/ (see README: Setup)"
[ -f data/atlas.db ] || fail "no database: run .venv/bin/python -m rag.build"
ls data/index/"$MODEL"_*.hnsw.faiss >/dev/null 2>&1 \
  || fail "no $MODEL index: run .venv/bin/python -m rag.build --model $MODEL"
ok "venv, database and $MODEL index found"

# 2. Ollama
command -v ollama >/dev/null || fail "ollama is not installed (brew install ollama)"
if curl -s --max-time 2 "$OLLAMA_URL/api/tags" >/dev/null; then
  ok "Ollama is already running"
else
  OLLAMA_KEEP_ALIVE=2h nohup ollama serve >"${TMPDIR:-/tmp}/ollama-demo.log" 2>&1 &
  for _ in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15; do
    curl -s --max-time 1 "$OLLAMA_URL/api/tags" >/dev/null && break
    sleep 1
  done
  curl -s --max-time 2 "$OLLAMA_URL/api/tags" >/dev/null \
    || fail "Ollama did not start (log: ${TMPDIR:-/tmp}/ollama-demo.log)"
  ok "started Ollama in the background"
fi
ollama list 2>/dev/null | grep -q "^$LLM" || fail "$LLM is not pulled: ollama pull $LLM"
ok "$LLM is available"

# 3. Load the answer model and keep it loaded
echo "  … loading $LLM into memory"
curl -s --max-time 180 "$OLLAMA_URL/api/generate" \
  -d "{\"model\":\"$LLM\",\"prompt\":\"\",\"keep_alive\":\"2h\"}" >/dev/null \
  || fail "could not load $LLM"
ok "$LLM loaded (kept in memory for 2 hours)"

# 4. Warm-up question: loads the embedder from the local cache (no network), falling back
#    to the network once if the cache is missing.
echo "  … warm-up question"
WARMUP="What is model extraction?"
if HF_HUB_OFFLINE=1 "$PY" -m rag.generate "$WARMUP" --model "$MODEL" -k "$K" >/dev/null 2>&1; then
  export HF_HUB_OFFLINE=1
  ok "warm-up answered (embedder loaded offline)"
elif "$PY" -m rag.generate "$WARMUP" --model "$MODEL" -k "$K" >/dev/null 2>&1; then
  ok "warm-up answered (embedder needed the network: stay online)"
else
  fail "warm-up failed; run it by hand to see why: $PY -m rag.generate \"$WARMUP\" --model $MODEL"
fi

echo
read -r -p "Ready. Press Enter to clear the screen and start the demo… " _
clear

ECHO=""
printf '\033[1mAsk MITRE ATLAS\033[0m  ·  %s retrieval, top %s passages, answers by %s\n' "$MODEL" "$K" "$LLM"
printf '\033[2m(:echo toggles echo mode · :clear · :q to quit)\033[0m\n\n'
while true; do
  read -r -e -p $'\033[1;33mAsk:\033[0m ' Q || { echo; break; }
  case "$Q" in
    "") continue ;;
    :q|:quit|exit) break ;;
    :clear) clear; continue ;;
    :echo)
      if [ -z "$ECHO" ]; then ECHO="--echo"; echo "echo mode on (no model calls)"
      else ECHO=""; echo "echo mode off"; fi
      continue ;;
  esac
  history -s "$Q"
  echo
  # Hide library start-up chatter (torch warning, Hub notice, progress bar); errors still show.
  "$PY" -m rag.generate "$Q" --model "$MODEL" -k "$K" $ECHO 2>&1 \
    | grep -v -E '^W[0-9]{4} |redirects\.py|Could not reach the Hub|Loading weights'
  echo
done
