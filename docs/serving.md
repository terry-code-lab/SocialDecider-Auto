# Serving and response contract

The repository's `scripts/serve.sh` follows the qualified model-card commands, with pinned model commits:

| Size | Artifact revision |
|---|---|
| 0.8B | `3ec552b4b067042b7e7dd6a9cbd8336c38c623d1` |
| 2B | `78f0d7abe8dd008fd82f2cf84fea5418ed39c00f` |
| 4B | `bde62283d4855b9bf99fbf086a1d173c4bc47f64` |

Frozen model tags/commits retain historical documentation. Current model cards may change independently of weights. Dependencies are vLLM 0.34.0, Transformers 5.22.2, tokenizers 0.23.3, torch 2.14.0 and safetensors 0.8.0, as declared in the released requirements.

## Configuration

```bash
CUDA_VISIBLE_DEVICES=0 SOCIALDECIDER_PORT=8001 \
  SOCIALDECIDER_WORKDIR="$PWD/.runtime-4b" bash scripts/serve.sh 4B
```

The server binds to `127.0.0.1`. For remote access, provide authentication and network controls suitable for your environment. `/health` is available for readiness. The script requires a new runtime directory because the installer does not overwrite an existing overlay. For manual commands, follow the pinned release model card's Quick start.

If installation or model loading fails, verify Python 3.12, the pinned dependencies, a compatible NVIDIA driver, and the compiler toolchain. Do not silently substitute a different vLLM version. CUDA/PyTorch binaries must match the host platform; this repository does not bundle driver compatibility libraries.

The reference configuration uses one active sequence, eager execution, a 2 GiB KV-cache budget, disabled prefix caching/chunked prefill, and no multimodal inputs. The full benchmark does not certify higher batch sizes. Raising concurrency or changing precision can change near-tie answers/probabilities. The limit is **16,384 encoded tokens**, with task-quality evidence limited to **8,192 tokens**.

## Request and response

Requests contain `state` and named `questions`. Every question has `type`, `instructions` and its criteria. Preserve nested criteria objects, option order and missing-versus-null Boolean definitions.

- `choice`: dictionary of option keys to definitions; returns `choice` and `probabilities`.
- `noul`: yes/no judgment; native probabilities use `yes` and `no`.
- `score`: ordered criteria list; native `score` is an expected index, not a rounded class. Take the maximum-probability index for the discrete level.

The optional `client.py` shipped with each model normalizes Boolean probabilities to `true`/`false` and adds an argmax `answer` for ordered scores. Do not recalibrate probabilities in the client.

No `trust_remote_code` flag is required for this vLLM release. It is not a generative chat endpoint. The free Space uses a separate Transformers implementation and limits context to 4,096 tokens; use the local serving workflow for the full benchmark.
