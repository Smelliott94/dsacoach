#!/bin/sh
cd "$(dirname "$0")" || exit 1
# Finder may not inherit the terminal's PATH. Use the environment created by uv.
if [ -x .venv/bin/python ]; then
  exec .venv/bin/python run.py
fi
echo "Run npm run setup in the project directory first."
exit 1
