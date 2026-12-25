#!/bin/bash
# Runs the app on a Mac, for testing. The app itself is made for Windows.
cd "$(dirname "$0")" || exit 1
if ! cmp -s requirements.txt .venv/installed.txt; then
  for v in 3.13 3.12 3.14 3.11 3; do
    for p in python$v /opt/homebrew/bin/python$v /usr/local/bin/python$v /Library/Frameworks/Python.framework/Versions/$v/bin/python3; do
      command -v "$p" >/dev/null && "$p" -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>/dev/null && PY="$p" && break 2
    done
  done
  if [ -z "$PY" ]; then
    echo "Install Python 3.11 or newer from python.org, then open this again."
    exit 1
  fi
  echo "Installing with $("$PY" --version). This takes a few minutes..."
  "$PY" -m venv .venv && .venv/bin/python -m pip install -r requirements.txt && cp requirements.txt .venv/installed.txt || { echo "Setup failed."; exit 1; }
fi
echo "Starting Filler Word Tracker. Closing this window closes the app."
.venv/bin/python -m filler_tracker
echo "App closed (code $?)."
