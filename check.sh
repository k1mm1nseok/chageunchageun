#!/bin/sh
set -eu
cd "$(dirname "$0")"
PYTHON_PATH="$PWD/.venv/bin/python"
export NOTICE_DISABLE_API=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TOKENIZERS_PARALLELISM=false
export NOTICE_PDF_PYTHON="$PYTHON_PATH"
cd work/notice-reader
"$PYTHON_PATH" - <<'PY'
import socket,unittest
def offline(*a,**k):raise AssertionError('Network disabled in tests')
socket.create_connection=offline
unittest.main(module=None,argv=['unittest','discover'])
PY
