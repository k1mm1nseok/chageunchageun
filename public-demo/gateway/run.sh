set -eu
: "${NOTICE_RUN_BUDGET:?Budget path required}" "${NOTICE_CAP_MICRO:?Budget cap required}" "${CC_STATE:?Set private settings directory}" "${PYTHONPATH:?Set source location}" "${V:?Python interpreter required}"
export NOTICE_MODEL=gpt-6-luna NOTICE_RUN_NAME=public206 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
exec "$V" -u "$(dirname "$0")/listen.py"
