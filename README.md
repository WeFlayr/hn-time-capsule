# HN Time Capsule, rerun with Weflayr adaptive routing

This is a fork of Andrej Karpathy's [hn-time-capsule](https://github.com/karpathy/hn-time-capsule).

In December 2025, Karpathy asked GPT-5.1 to grade the Hacker News comments of December 2015 with ten years of hindsight ([his blog post](https://karpathy.bearblog.dev/auto-grade-hn/), [his results](https://karpathy.ai/hncapsule/)). He reports 930 calls for about $58.

This fork reruns his exact prompts a year later through the [Weflayr](https://weflayr.com) gateway. Weflayr benchmarked 11 models on 100 of his articles, then routed the other 829 articles between two cheaper models. The result is about $14.50 instead of $58 for the full experiment, for answers that two judge models prefer to his in 77% of duels.

[![Leaderboard on 829 of Karpathy's prompts: glm-5.3-flash + deepseek-v4.1-flash 77% for $12.92, deepseek-v4.1-flash alone 54% for $10.68, Karpathy's original GPT-5.1 answers 50% for $51.70, GPT-5.1 rerun 41% for $48.91, muse-ember 35% for $1.64](docs/assets/leaderboard.png)](https://weflayr.com/hncapsule/)

## Explore the results

<table>
  <tr>
    <td width="50%" valign="top">
      <a href="https://weflayr.com/hncapsule/"><img src="docs/assets/card-site.png" alt="An article page of the site, with Karpathy's answer and the Weflayr answer side by side"></a>
      <br><b><a href="https://weflayr.com/hncapsule/">Both answers, side by side</a></b>
      <br>Every article of December 2015 with Karpathy's answer, the new answer and the judges' verdicts.
    </td>
    <td width="50%" valign="top">
      <a href="https://weflayr.com/hncapsule/hall-of-fame/"><img src="docs/assets/card-hall-of-fame.png" alt="The top 10 commenters from Weflayr's grades next to the top 10 from Karpathy's grades"></a>
      <br><b><a href="https://weflayr.com/hncapsule/hall-of-fame/">The Hall of Fame</a></b>
      <br>The most prescient commenters of December 2015, ranked from both sets of grades.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <a href="https://huggingface.co/datasets/Weflayr/hn-time-capsule-routing"><img src="docs/assets/card-dataset.png" alt="The dataset page on Hugging Face"></a>
      <br><b><a href="https://huggingface.co/datasets/Weflayr/hn-time-capsule-routing">The dataset on Hugging Face</a></b>
      <br>The 4,972 answers of the six runs and the 2,478 judgments, with the cost, tokens and served model of each call.
    </td>
    <td width="50%" valign="top">
      <a href="https://weflayr.com/blog/karpathy-hn-time-capsule/"><img src="docs/assets/card-blog.png" alt="The blog post: Karpathy spent $58 on GPT-5.1 to grade Hacker News. I got better results for $14.50."></a>
      <br><b><a href="https://weflayr.com/blog/karpathy-hn-time-capsule/">The blog post</a></b>
      <br>How the experiment ran and what it means if you send the same prompt thousands of times.
    </td>
  </tr>
</table>

## What stays the same

Only the model changes. Karpathy's prompts, his answer parser and his Hall of Fame formula are untouched. His inputs come from his own archive ([data.zip](https://karpathy.ai/hncapsule/data.zip)): the same 929 articles, the same article text and the same comment threads. As in his code, the calls send no tools, so no model can search the web.

`pipeline.py` gets four additions:

- `--backend weflayr` sends the same `responses.create` call through the Weflayr gateway instead of OpenAI.
- `--model` accepts a Weflayr routing strategy (`strategy/<slug>:<version>`), and `--reasoning-effort router` lets the strategy pick the effort per call.
- `--data-root` and `--output-root` give each run its own data and output trees.
- Each answer is saved with a `usage.json` holding the served model, the provider, the tokens, the cost and the latency.

Karpathy's original README is in [KARPATHY_README.md](KARPATHY_README.md).

## How the experiment ran

![The experiment: 100 of Karpathy's 929 calls go to a Weflayr benchmark on 11 models, which builds the routing strategy for the other 829 articles](docs/assets/experiment.png)

1. **Split.** The 100 articles that the Weflayr benchmark replayed form the benchmark set. The other 829 articles are the test set. Every number below comes from the test set only ([experiment/splits.json](experiment/splits.json)).
2. **Benchmark.** Weflayr replayed the 100 benchmark calls on 11 models at several reasoning levels. A judge compared each answer with Karpathy's GPT-5.1 answer: better, equivalent or worse ([experiment/benchmark_report.json](experiment/benchmark_report.json)).
3. **Strategies.** From the benchmark, Weflayr built two routing strategies ([experiment/strategies.json](experiment/strategies.json)). The best-quality strategy (`hn-capsule-sc`) looks for the best answers without exceeding GPT-5.1's price. The lowest-cost strategy (`hn-capsule-sq`) looks for the cheapest model that keeps GPT-5.1's quality.
4. **Runs.** Six runs answered the 829 test articles: the two strategies, three single models and a GPT-5.1 rerun for an up-to-date price ([experiment/run_arm.sh](experiment/run_arm.sh)).
5. **Judges.** On 310 test articles, ten per day, two judge models (`claude-sonnet-5.5` and `gemini-4-hydrogen`) compared four of the runs with Karpathy's original answers. Each judge read the task and both answers in a random order, without knowing which system wrote which ([experiment/judge.py](experiment/judge.py)).

![Weflayr benchmark on 100 of Karpathy's calls: each model and reasoning level by cost against GPT-5.1 and ratio of better to worse answers](docs/assets/benchmark.png)

For each new article, the best-quality strategy finds the most similar benchmark calls and sends the article to the model that most often beat GPT-5.1 on them. It sent 427 articles to `glm-5.3-flash` and 402 to `deepseek-v4.1-flash-1017`.

## Results

All figures are on the 829 test articles. Costs are Weflayr's billed totals, failed and timed-out calls included.

| Run | Cost | Win score against Karpathy (95% interval) | Both judges say better | Both judges say worse |
| - | - | - | - | - |
| Karpathy's original, GPT-5.1 (2025) | about $51.70 ($58 for 930 calls, scaled to 829) | 50% by definition | | |
| GPT-5.1 rerun (2026) | $48.91 | 40.9% ± 3.7 | 30 | 88 |
| **Best quality strategy (`hn-capsule-sc`)** | **$12.92** | **77.3% ± 3.3** | **164** | **19** |
| Lowest cost strategy (`hn-capsule-sq`) | $1.64 | 35.3% ± 3.9 | 36 | 127 |
| `deepseek-v4.1-flash-1017` alone | $10.68 | 53.7% ± 3.7 | 66 | 53 |
| `glm-5.3-flash` alone | $2.16 | not judged | | |
| `muse-ember` alone | $1.87 | not judged | | |

The win score counts a win as 1 and a tie as 0.5, averaged over both judges. 50% means equal to Karpathy.

![Share of duels won against Karpathy's answer: Weflayr adaptive routing 77%, deepseek-v4.1-flash-1017 alone 54%, GPT-5.1 rerun 41%](docs/assets/quality.png)

![Cost of Karpathy's full experiment (930 calls): $58 with GPT-5.1, $14.50 with Weflayr adaptive routing](docs/assets/cost.png)

Scaled to Karpathy's 930 calls, the best-quality strategy costs about $14.50. The Weflayr benchmark cost $47.15, once. The full results, with format checks, grade agreement and Hall of Fame overlap, are in [docs/results.md](docs/results.md).

## Hall of Fame

Karpathy's code ranks the commenters of the month from their grades. The site applies his formula, unchanged, to both sets of answers.

[![Top 10 from Weflayr's grades and top 10 from Karpathy's grades, with each commenter's rank in the other list](docs/assets/hall-of-fame.png)](https://weflayr.com/hncapsule/hall-of-fame/)

The two top 10s share four names: tokenadult, hannob, tptacek and pcwalton. A plain GPT-5.1 rerun shares 3 of Karpathy's top 10.

## Limits

- The judges are models. They agree on the overall verdict for 39% to 60% of articles.
- The judges and the 2026 models know events after GPT-5.1's training cutoff, which favors the newer models on historical accuracy.
- The best-quality strategy was slow: about seven hours for the 829 articles, against 79 minutes for GPT-5.1.
- The Hall of Fame is unstable: a plain GPT-5.1 rerun shares only 3 of Karpathy's top 10 commenters.
- Rankings cover the 829 test articles, not all 929.

## Rerun it with another model

The test set, the parser and the judging script are in this repository, so you can add a run with any model and compare it with Karpathy's answers.

```bash
uv sync
curl -LO https://karpathy.ai/hncapsule/data.zip && unzip data.zip   # Karpathy's inputs and answers, in data/
echo "WEFLAYR_API_KEY=your-key" > .env

# Answer the test articles with one model or one strategy, through the Weflayr gateway
experiment/run_arm.sh routed-sc strategy/hn-capsule-sc:1 router
experiment/run_arm.sh gpt-5.1 gpt-5.1 medium

# Parse the grades, compare with Karpathy's answers and judge
uv run python experiment/compare.py --lenient
uv run python experiment/judge.py --arms routed-sc,gpt-5.1
```

A routing strategy belongs to the Weflayr workspace that built it. To route with your own strategy, import the calls into Weflayr, run a benchmark and create a strategy from it. The [Weflayr docs](https://docs.weflayr.com/concepts/benchmarking) explain each step.

## Files

The answers and the judgments are not in this repository. They are in the [Hugging Face dataset](https://huggingface.co/datasets/Weflayr/hn-time-capsule-routing), joined to Karpathy's archive by `item_id`.


| Path | Content |
| - | - |
| `pipeline.py` | Karpathy's pipeline, with the Weflayr backend added |
| `experiment/prepare_run.py` | Copies Karpathy's inputs, without his answers, into `runs/<run>/data` |
| `experiment/run_arm.sh` | Answers the test articles with one model or strategy |
| `experiment/compare.py` | Parses every run with Karpathy's parser and compares it with his answers |
| `experiment/judge.py` | Blind pairwise judging against Karpathy's answers |
| `experiment/build_hf_dataset.py` | Builds the dataset of answers and judgments |
| `experiment/splits.json` | Benchmark and test sets, and the judge sample |
| `experiment/strategies.json` | The two routing strategies |
| `experiment/results.json`, `results_lenient.json`, `judge_results.json` | Comparison and judging results |
| `experiment/billed.json`, `weflayr_billing_2026-12-08.json` | Billed cost per run |
| `docs/results.md` | All results, in one page |

## Credits

The idea, the prompts, the pipeline and the original answers are Andrej Karpathy's. This fork only changes which models answer. The rerun was made by [Sébastien Conejo](https://github.com/SebConejo) at [Weflayr](https://weflayr.com).
