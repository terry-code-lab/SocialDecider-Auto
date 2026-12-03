# Automotive bilingual holdout benchmark

| Model | Size class | Chinese accuracy | English accuracy | Combined accuracy | Combined case exact |
|---|---:|---:|---:|---:|---:|
| Qwen3.8-27B | 27B | 91.36% | 89.32% | 90.34% | 88.82% |
| d3-flash | 9B | 90.81% | 87.56% | 89.19% | 87.68% |
| SocialDecider-Auto-4B | 4B | 91.25% | 86.74% | 88.99% | 87.47% |
| SocialDecider-Auto-0.8B | 0.8B | 90.26% | 84.31% | 87.29% | 85.49% |
| SocialDecider-Auto-2B | 2B | 90.59% | 83.98% | 87.29% | 85.43% |
| LemonDecider | 4B | 87.78% | 85.03% | 86.41% | 84.65% |
| d3-mini | 4B | 87.62% | 84.31% | 85.97% | 83.92% |
| kev-4b | 4B | 87.23% | 82.66% | 84.95% | 82.64% |
| clef-flash | 9B | 83.10% | 80.85% | 81.98% | 79.25% |
| d3-nano | 2B | 78.10% | 79.97% | 79.03% | 76.49% |
| d1-2B | 2B | 68.96% | 78.54% | 73.75% | 70.95% |
| d3-lite | 0.8B | 72.92% | 66.15% | 69.54% | 66.05% |
| d1-3B | 3B | 68.19% | 67.09% | 67.64% | 63.57% |

## Method and interpretation

The primary comparison uses each complete original request. Each language has **1,489 cases / 1,817 decisions**. The combined score pools **2,978 language-specific cases / 3,634 decisions** with equal language weight. They are paired versions of 1,489 source cases, not independent source examples. Accuracy gives each decision equal weight; case exact match requires every answer in that language-specific case to be correct. Failures count as incorrect.

The English default includes all **629 review-flagged translations** and **860 check-passed cases**. Flags are preserved; they are not proof of mistranslation, and passing is not human certification. Original and new cohorts contribute 754 and 735 cases. All 13 models completed 1,489 full English requests and 1,817 actual single-question requests: **42,978 requests with valid outputs**. The two views are reported separately, never pooled. Chinese results reuse saved predictions on the identical case IDs.

Chinese references were selected by three API reviewers: qwen3.8-max-0902 plus agreement from deepseek-v4.1-flash-1017 or qwen3.8-flash. All three results must be present and every question in a retained case must qualify. Of 2,000 sampled cases, 1,489 were retained; ambiguous, unsupported or failed cases were excluded. These are AI-adjudicated references, not human gold. English reference labels are mapped from Chinese, without an independent English vote.

DeepSeek Flash translated most material; local Qwen3.8-27B handled API-failure fallback and translation review. Qwen therefore participated in dataset preparation, which may favor its interpretations. This benchmark measures translated Chinese automotive social text, not general native-English performance. Historical holdout exposure, teacher-family bias and agreement-based selection remain limitations.

SocialDecider used its released BF16 vLLM 0.34.0 overlay, one active sequence, 16,384-token capacity, seed 3407 and unchanged calibration. Native fixture parity was checked. Other decision models used their native decision runtimes with full policies and option order preserved. Qwen27B used a fixed wrapper, nonthinking mode, temperature 0, seed 3407 and 512-token constrained JSON output. No inputs were truncated and no prompts were tuned on English outcomes. Different runtimes/concurrency prevent a controlled speed comparison. Model sizes are advertised classes, not exact parameter counts. Jev and Laya are not included in this 13-model comparison.

The inherited schema macro-F1 assigns zero to absent allowed classes, then averages schemas equally. Its perfect-prediction ceiling on this set is **43.79% across 182 schemas**. Use accuracy and case exact match for headline comparisons. This F1 is not interchangeable with the older migration evaluation's pooled-label macro-F1 or with external leaderboard scores.

Qwen27B leads SocialDecider-4B by **2.59 percentage points in English**, with paired source-component bootstrap 95% CI **0.82–4.31** (2,000 replicates, seed 3407). That gap is **0.58 points on check-passed cases** and **5.26 on flagged cases**. d3-flash leads 4B by **0.83 points**, CI **−0.88–2.51**, which includes zero. Intervals do not capture annotation/translation uncertainty and have no multiple-comparison correction. No combined-score significance claim is made.

See [summary CSV](../benchmarks/summary.csv), [all task scores](../benchmarks/tasks.csv), [combined CSV](../benchmarks/combined.csv), [model revisions and protocol](../benchmarks/protocol.json), and [English predictions](../benchmarks/predictions). The English dataset is public; the separate Chinese source dataset remains unpublished. Public benchmark adapters below support the released choice-task dataset. Other models may need native input/output adapters; preserving the full request and option order is required.
