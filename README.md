# SocialDecider-Auto

Open-weight models for policy-conditioned automotive text decisions. Supply text or JSON, your monitoring instructions, and decision criteria; the model returns categorical choices, Boolean judgments or ordered scores with probability distributions.

[Free GPU playground](https://huggingface.co/spaces/terry-ai/SocialDecider-Auto-Playground) · [English benchmark](https://huggingface.co/datasets/terry-ai/SocialDecider-Auto-Holdout-EN-v1.0) · [Model collection](https://huggingface.co/collections/terry-ai/socialdecider-auto-v10-6b0ec9ca770e58a601f7eba9)

| Model | Chinese accuracy | English accuracy | Combined accuracy |
|---|---:|---:|---:|
| [0.8B](https://huggingface.co/terry-ai/SocialDecider-Auto-0.8B-v1.0) | 90.26% | 84.31% | 87.29% |
| [2B](https://huggingface.co/terry-ai/SocialDecider-Auto-2B-v1.0) | 90.59% | 83.98% | 87.29% |
| [4B](https://huggingface.co/terry-ai/SocialDecider-Auto-4B-v1.0) | 91.25% | 86.74% | 88.99% |

Each language has 1,489 cases / 1,817 decisions. Combined results pool paired language versions. References are AI-adjudicated; English is translated Chinese social text, including 629 review-flagged cases. See the [13-model comparison and methods](docs/benchmark.md) for task scores, review sensitivity, baseline settings and limitations. These are not Jev Decision Index scores.

## Technical report

[**SocialDecider-Auto: Small Policy-Conditioned Models for Automotive Text Decisions** (PDF)](https://huggingface.co/terry-ai/SocialDecider-Auto-4B-v1.0/resolve/main/docs/SocialDecider-Auto-Technical-Report-v1.0.pdf) — Huan Wang, 2026.

The report describes the training and workflow-repair recipe, separate Chinese and English benchmark results, native vLLM serving validation, and limitations.

## Serve a model

Use a dedicated Python 3.12 environment, NVIDIA GPU/driver and a C/C++ compiler. The released integration was tested on A800 GPUs. It requires **vLLM 0.34.0 with the included compatibility overlay**; unpatched stock vLLM and other vLLM versions are not qualified.

```bash
git clone https://github.com/terry-code-lab/SocialDecider-Auto.git
cd SocialDecider-Auto
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
bash scripts/serve.sh 0.8B
```

Use `2B` or `4B` instead to serve another size. The script downloads pinned release artifacts, installs pinned dependencies, creates an isolated overlay, and starts `vllm serve`. It does not modify the installed vLLM source. Weights download automatically. Use `CUDA_VISIBLE_DEVICES=0` to select a GPU. Press Ctrl+C to stop. A fresh `SOCIALDECIDER_WORKDIR` is required for another installation. See [serving details](docs/serving.md).

## Make a request

From another terminal:

```bash
curl --fail http://127.0.0.1:8000/v1/systemone \
  -H 'Content-Type: application/json' \
  --data-binary @examples/english.json
```

The new English example demonstrates `choice`, `noul` and `score`. The response is an `answers` object with probabilities per question. Native Boolean probability keys are `yes`/`no`; ordered `score` is the expected index, while the discrete answer is the probability argmax. This is a decision endpoint, not a chat-completion API. `/v1/decisions` uses a different upstream contract.

## Benchmark the English test set

The benchmark client/scorers use Python's standard library. Install `huggingface_hub` for downloading:

```bash
python -m pip install huggingface_hub
hf download terry-ai/SocialDecider-Auto-Holdout-EN-v1.0 \
  --repo-type dataset --revision v1.0 --local-dir benchmark-data
python scripts/benchmark.py --test benchmark-data/test.jsonl \
  --endpoint http://127.0.0.1:8000/v1/systemone --output predictions.jsonl
python scripts/score_paired.py --test benchmark-data/test.jsonl \
  --predictions predictions.jsonl --output scores.json
```

Send only `request_json` to the model. References, annotations, label mappings and review metadata are evaluator-only. This dataset contains categorical choice questions; the benchmark client validates that contract, preserves full policies and option order, and counts failed requests through missing predictions. It writes new files only, performs no retries and returns a nonzero exit code if any request fails. Scoring still runs on the resulting file. Run the score command separately after such a failure.

For actual single-question inference, use `--view single` and a new output filename. It regroups answers by source case for scoring. Do not merge the two views as independent examples. For the optional 860-case check-passed subset, use `eligible.jsonl` for both inference and scoring. All 1,489 cases are the primary benchmark. Set `SOCIALDECIDER_API_KEY` if your endpoint requires bearer authentication; the client bypasses proxy environment variables for local serving.

To verify published results without a GPU:

```bash
python scripts/score_paired.py --test benchmark-data/test.jsonl \
  --predictions benchmarks/predictions/SocialDecider-Auto-4B-en-joint.jsonl \
  --output published-4b-scores.json
```

Expected accuracy is `0.8673637864611998` (86.74%). Saved English predictions for all 13 models and both views are included. For other models, implement a native adapter that sends the complete request and exports `{"id":"sda_...","labels":{"question_id":"exact English option key"}}`. Chat models need a suitable constrained-output wrapper; they cannot be substituted into this native endpoint client directly.

## Scope and limits

SocialDecider targets automotive text analytics with explicit monitoring policies. The release supports 1–12 questions, up to 100 categorical options/score levels, 8K quality evidence and 16K tested serving capacity. Overlength input is rejected rather than truncated. The playground has a separate 4,096-token limit and Transformers runtime. Images, audio, video, autonomous driving, safety-critical decisions and broad native-English generalization are not validated.

## Licensing

Model weights: Apache-2.0. The downloaded runtime includes component-specific licenses, including AGPL-3.0-only training-head source and Apache-2.0 vLLM/Clef components; see each model's notices. This companion repository does not relicense those components. **Dataset licensing is unspecified** at the publisher's request; public access is not an open-data license. No blanket license is asserted for this companion repository. See [LICENSING.md](LICENSING.md).
