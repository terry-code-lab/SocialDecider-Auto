#!/usr/bin/env bash
# Install into an already activated, dedicated Python 3.12 environment.
set -euo pipefail
model_size="${1:-0.8B}"
case "$model_size" in
  0.8B) model_revision=3ec552b4b067042b7e7dd6a9cbd8336c38c623d1 ;;
  2B) model_revision=78f0d7abe8dd008fd82f2cf84fea5418ed39c00f ;;
  4B) model_revision=bde62283d4855b9bf99fbf086a1d173c4bc47f64 ;;
  *) echo 'Usage: bash scripts/serve.sh {0.8B|2B|4B}' >&2; exit 2 ;;
esac
python -c 'import sys; assert sys.version_info[:2] == (3, 12), "Use a dedicated Python 3.12 environment"'
model_repo="terry-ai/SocialDecider-Auto-${model_size}-v1.0"
artifact_dir="${SOCIALDECIDER_WORKDIR:-$PWD/.runtime}/${model_size}"
runtime_dir="$artifact_dir/vllm-runtime"
if [ -e "$runtime_dir" ]; then
  echo "Runtime directory already exists: $runtime_dir. Choose a fresh SOCIALDECIDER_WORKDIR." >&2
  exit 2
fi
python -m pip install huggingface_hub
hf download "$model_repo" --revision "$model_revision" --local-dir "$artifact_dir/model" \
  --include requirements.txt install_compat.py 'compat/*' example_request.json client.py
python -m pip install -r "$artifact_dir/model/requirements.txt"
python "$artifact_dir/model/install_compat.py" --output "$runtime_dir"
export PYTHONPATH="$runtime_dir${PYTHONPATH:+:$PYTHONPATH}"
export UNSLOTH_CLEF_FAST=1
export VLLM_WORKER_MULTIPROC_METHOD=spawn
exec vllm serve "$model_repo" --revision "$model_revision" \
  --served-model-name "SocialDecider-Auto-${model_size}" \
  --runner pooling --dtype bfloat16 --host 127.0.0.1 --port "${SOCIALDECIDER_PORT:-8000}" \
  --max-model-len 16384 --max-num-seqs 1 --max-num-batched-tokens 32768 \
  --kv-cache-memory-bytes 2147483648 --enforce-eager \
  --no-enable-prefix-caching --no-enable-chunked-prefill \
  --limit-mm-per-prompt '{"image":0,"video":0}' --seed 3407 --disable-log-requests
