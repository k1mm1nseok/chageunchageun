#!/bin/sh
set -eu
cd "$(dirname "$0")"
umask 077
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python model.py "$@"
.venv/bin/python work/notice-reader/build.py
