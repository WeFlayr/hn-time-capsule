"""Build the Hugging Face dataset folder runs/hf-dataset from the saved runs.

It holds the six runs' answers and the judgments. Karpathy's prompts and original answers are not copied:
they are in his own archive (https://karpathy.ai/hncapsule/data.zip), joined by item_id.
Usage: python experiment/build_hf_dataset.py
"""
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import pipeline  # noqa: E402

RUNS = {
    "routed-sq": "hn-capsule-sq", "routed-sc": "hn-capsule-sc", "muse-ember": "muse-ember",
    "glm-5.3-flash": "glm-5.3-flash", "deepseek-v4.1-flash-1017": "deepseek-v4.1-flash-1017", "gpt-5.1": "gpt-5.1-rerun",
}
out = Path("runs/hf-dataset")
shutil.rmtree(out, ignore_errors=True)
(out / "results").mkdir(parents=True)
articles = json.load(open("experiment/splits.json"))["articles"]

n = 0
with open(out / "answers.jsonl", "w") as f:
    for folder, run in RUNS.items():
        for item, a in sorted(articles.items()):
            d = Path("runs") / folder / "data" / a["date"] / item
            if a["set"] != "test" or not (d / "response.md").exists():
                continue
            text = (d / "response.md").read_text()
            u = json.load(open(d / "usage.json"))
            us = u.get("usage") or {}
            dep = u.get("weflayr_deployment") or {}
            meta = json.load(open(Path("data") / a["date"] / item / "meta.json"))
            grades = pipeline.parse_grades(text)
            f.write(json.dumps({
                "run": run, "item_id": item, "hn_date": a["date"], "title": meta["title"], "hn_url": meta["hn_url"],
                "in_judge_sample": a["judge_sample"],
                "requested_model": u.get("requested_model"), "requested_reasoning_effort": u.get("requested_reasoning_effort"),
                "served_model": dep.get("model"), "served_provider": dep.get("provider"),
                "reported_reasoning_effort": (u.get("reasoning") or {}).get("effort"), "status": u.get("status"),
                "input_tokens": us.get("input_tokens"), "output_tokens": us.get("output_tokens"),
                "reasoning_tokens": (us.get("output_tokens_details") or {}).get("reasoning_tokens"),
                "cost_usd": us.get("cost"), "latency_s": u.get("latency_s"),
                "response": text,
                "grades": [{"user": k, "grade": v["grade"], "rationale": v["rationale"]} for k, v in grades.items()],
                "interestingness_score": pipeline.parse_interestingness_score(text),
            }, ensure_ascii=False) + "\n")
            n += 1
print("answers", n)

n = 0
with open(out / "judgments.jsonl", "w") as f:
    for p in sorted(Path("runs/judges").glob("*/*/*.json")):
        j = json.load(open(p))
        us = j.get("usage") or {}
        f.write(json.dumps({
            "run": RUNS[j["arm"]], "item_id": j["item_id"], "judge": j["judge"],
            "karpathy_answer_shown_first": j["karpathy_first"],
            **{c: {"arm": "run", "karpathy": "karpathy", "tie": "tie"}[j[c]] for c in
               ["historical_accuracy", "fidelity_to_thread", "grade_justification", "prompt_and_format_compliance", "overall"]},
            "reason": j.get("reason", ""),
            "input_tokens": us.get("input_tokens"), "output_tokens": us.get("output_tokens"),
            "reasoning_tokens": (us.get("output_tokens_details") or {}).get("reasoning_tokens"),
            "cost_usd": us.get("cost"), "latency_s": j.get("latency_s"),
        }, ensure_ascii=False) + "\n")
        n += 1
print("judgments", n)

with open(out / "articles.jsonl", "w") as f:
    for item, a in sorted(articles.items()):
        meta = json.load(open(Path("data") / a["date"] / item / "meta.json"))
        f.write(json.dumps({"item_id": item, "hn_date": a["date"], "title": meta["title"], "hn_url": meta["hn_url"],
                            "split": a["set"], "in_judge_sample": a["judge_sample"]}, ensure_ascii=False) + "\n")
for name in ["results.json", "results_lenient.json", "judge_results.json", "billed.json", "weflayr_billing_2026-12-08.json", "strategies.json"]:
    shutil.copy2(Path("experiment") / name, out / "results" / name)
print("built", out)
