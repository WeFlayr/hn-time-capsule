# HN Time Capsule on Weflayr adaptive routing: results

All figures are on the 829 test articles. The 100 articles that the Weflayr benchmark `29b8d714-2bdc-4f2b-8e61-7d629be80c11` replayed to build the strategies are excluded (`experiment/splits.json`). Prompts, parser and Hall of Fame formula are Karpathy's, unchanged. No tools and no web search.

## Cost, format and closeness to Karpathy's answers

| Run | Billed cost | Answers | Read by his parser | Read with a tolerant heading | Real commenter names | Grades within one notch | Top 10 shared | Top 100 shared | Ranking correlation |
| - | - | - | - | - | - | - | - | - | - |
| Karpathy's original (GPT-5.1, 2025) | about $51.70 ($58 for 930 calls, scaled to 829) | 829 | 816 | 827 | 98.1% | n/a | n/a | n/a | n/a |
| GPT-5.1 rerun | $48.91 | 829 | 782 | 826 | 98.0% | 67% | 3 | 43 | 0.75 |
| Routed, lowest cost (`hn-capsule-sq`) | $1.64 | 828 | 820 | 825 | 98.6% | 51% | 3 | 32 | 0.65 |
| Routed, best quality (`hn-capsule-sc`) | $12.92 | 829 | 690 | 827 | 99.3% | 60% | 4 | 27 | 0.66 |
| `muse-ember` alone | $1.87 | 828 | 816 | 825 | 98.7% | 51% | 4 | 34 | 0.65 |
| `glm-5.3-flash` alone | $2.16 | 829 | 550 | 828 | 98.2% | 56% | 1 | 24 | 0.59 |
| `deepseek-v4.1-flash-1017` alone | $10.68 | 829 | 809 | 824 | 99.3% | 61% | 4 | 30 | 0.70 |

Billed cost is Weflayr's total for the run's call name, failed and timed-out calls included. `hn-capsule-sc` paid $4.24 for calls that timed out.

## Which models answered

- Routed, lowest cost (`hn-capsule-sq`): muse-ember-1.0 828
- Routed, best quality (`hn-capsule-sc`): glm-5.3-flash 427, deepseek-v4.1-flash-1017 323, deepseek-v4.1-flash-1017-maas 71, deepseek-v4-1-flash-1017 8
- `hn-capsule-sq` used `muse-ember` at medium effort for 792 answers and at a higher effort for 36.

## Blind judgment against Karpathy's answers

310 test articles, 10 per day. Two judges, `claude-sonnet-5.5` and `gemini-4-hydrogen`, each read the task, Karpathy's answer and the run's answer in a random order. Win score counts a win as 1 and a tie as 0.5, averaged over both judges; 50% means equal to Karpathy.

| Run | Win score (95% interval) | `claude-sonnet-5.5`: better / tie / worse | `gemini-4-hydrogen`: better / tie / worse | Both judges say better | Both say worse |
| - | - | - | - | - | - |
| GPT-5.1 rerun | 40.9% ± 3.7 | 42% / 4% / 54% | 19% / 39% / 43% | 30 | 88 |
| Routed, lowest cost (`hn-capsule-sq`) | 35.3% ± 3.9 | 43% / 4% / 53% | 17% / 17% / 66% | 36 | 127 |
| Routed, best quality (`hn-capsule-sc`) | 77.3% ± 3.3 | 84% / 1% / 15% | 59% / 23% / 18% | 164 | 19 |
| `deepseek-v4.1-flash-1017` alone | 53.7% ± 3.7 | 66% / 3% / 31% | 26% / 27% / 47% | 66 | 53 |

Per-criterion counts are in `experiment/judge_results.json`.

## Limits

- The judges agree on the overall verdict for 39% to 60% of articles. `claude-sonnet-5.5` picks the second answer about twice as often as the first; the random order cancels this on average.
- Judges and 2026 models know events after GPT-5.1's training cutoff, which favors the newer models on historical accuracy.
- The judges read the text. They do not apply Karpathy's parser, which rejects headings written `## 5. Final grades`.
- `muse-ember` gave no answer for article 10754917: Meta's content filter refused the prompt.
- The Hall of Fame is unstable: a GPT-5.1 rerun shares 3 of Karpathy's top 10.
- Rankings cover 829 of the 929 articles.

## Spend

- Six runs: $78.17. Smoke test: $0.06. Judges: $105.67 billed ($101.12 for the 2,478 judgments kept). Weflayr benchmark: $47.15.

## Files

- `experiment/splits.json`, `strategies.json`, `results.json`, `results_lenient.json`, `billed.json`, `judge_results.json`.
- `experiment/prepare_run.py`, `run_arm.sh`, `compare.py`, `judge.py`.
- `runs/<run>/data`: every answer with its `usage.json`. `runs/<run>/output/hall-of-fame.html`: the rendered site. `runs/judges`: every judgment.
