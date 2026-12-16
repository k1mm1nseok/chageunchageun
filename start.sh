#!/bin/sh
set -eu
cd "$(dirname "$0")"
umask 077
PYTHON_PATH="$PWD/.venv/bin/python"
if [ ! -x "$PYTHON_PATH" ]; then
  echo "먼저 sh setup.sh 를 실행해 주세요." >&2
  exit 1
fi
for util in pdfinfo pdftoppm pdftotext pdfimages; do
  command -v "$util" >/dev/null || { echo 'Poppler 설치가 필요합니다.' >&2;exit 1; }
done
export NOTICE_PDF_PYTHON="$PYTHON_PATH"
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TOKENIZERS_PARALLELISM=false
export NOTICE_MODEL=gpt-6-luna
export NOTICE_RUN_NAME=local NOTICE_RUN_BUDGET="$PWD/.local/budget"
export NOTICE_CAP_MICRO="${NOTICE_CAP_MICRO:-2000000}"
if [ "$(uname)" = Darwin ] && [ ! -x .local/bin/notice-ocr ]; then
  mkdir -p .local/bin
  /usr/bin/swiftc -O work/notice-reader/ocr.swift -o .local/bin/notice-ocr
fi
"$PYTHON_PATH" work/notice-reader/build.py
exec "$PYTHON_PATH" work/notice-reader/server.py
