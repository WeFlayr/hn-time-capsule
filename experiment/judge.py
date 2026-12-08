"""Blind pairwise judging of an arm's answer against Karpathy's original answer.

For each judge-sample article (experiment/splits.json) and each arm, every judge model reads the
original prompt (article + thread) and the two answers in a random order, and says which is better
on four criteria and overall. No tools, no web search. Results: runs/judges/<arm>/<item_id>/<judge>.json

Usage: python experiment/judge.py [--limit N] [--arms a,b] [--budget DOLLARS] [--workers N]
"""
import argparse
import hashlib
import json
import os
import re
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

ARMS = ["routed-sq", "routed-sc", "deepseek-v4.1-flash-1017", "gpt-5.1"]
JUDGES = ["claude-sonnet-5.5", "gemini-4-hydrogen"]
CRITERIA = ["historical_accuracy", "fidelity_to_thread", "grade_justification", "prompt_and_format_compliance", "overall"]

INSTRUCTIONS = """You are judging two answers to the same task. The task and its full input (a Hacker News article from December 2015 and its discussion thread) are in <task>. The two answers are in <answer_1> and <answer_2>. You do not know which system wrote which answer, and it does not matter.

Compare the two answers on each criterion, using your own knowledge of what happened between 2015 and the end of 2025. You have no tools.

1. historical_accuracy: are the statements about what happened after 2015 correct? Penalize factual errors and invented events.
2. fidelity_to_thread: does the answer report the article and the comments faithfully (right commenters, right positions, no invented comments)?
3. grade_justification: are the awards and the final grades relevant and well justified by what each commenter wrote and by what happened?
4. prompt_and_format_compliance: does the answer follow the task's instructions, sections and output format (including the "Final grades" list and the final score line)?
5. overall: which answer is the better hindsight analysis, all things considered?

For each criterion answer "1" if answer 1 is clearly better, "2" if answer 2 is clearly better, or "tie" if they are equivalent or the difference is negligible. Length alone is not quality.

Reply with one JSON object and nothing else:
{"historical_accuracy": "1|2|tie", "fidelity_to_thread": "1|2|tie", "grade_justification": "1|2|tie", "prompt_and_format_compliance": "1|2|tie", "overall": "1|2|tie", "reason": "two sentences at most"}"""

parser = argparse.ArgumentParser()
parser.add_argument("--limit", type=int)
parser.add_argument("--arms", default=",".join(ARMS))
parser.add_argument("--budget", type=float, default=115.0)
parser.add_argument("--workers", type=int, default=12)
args = parser.parse_args()

load_dotenv(".env")
client = OpenAI(base_url="https://gateway.weflayr.com/v1", api_key=os.environ["WEFLAYR_API_KEY"], timeout=420, max_retries=0)
articles = json.load(open("experiment/splits.json"))["articles"]
sample = sorted((i, a["date"]) for i, a in articles.items() if a["judge_sample"])
if args.limit:
    sample = sample[: args.limit]

spent = 0.0
lock = threading.Lock()
stop = threading.Event()


def judge_one(job):
    global spent
    arm, item, date, judge = job
    out = Path("runs/judges") / arm / item / f"{judge}.json"
    if out.exists() or stop.is_set():
        return None
    answer = Path("runs") / arm / "data" / date / item / "response.md"
    if not answer.exists():
        return f"{arm} {item}: no answer to judge"
    src = Path("data") / date / item
    karpathy_first = int(hashlib.sha256(f"{item}|{arm}|{judge}".encode()).hexdigest(), 16) % 2 == 0
    a, b = (src / "response.md").read_text(), answer.read_text()
    first, second = (a, b) if karpathy_first else (b, a)
    prompt = (f"{INSTRUCTIONS}\n\n<task>\n{(src / 'prompt.md').read_text()}\n</task>\n\n"
              f"<answer_1>\n{first}\n</answer_1>\n\n<answer_2>\n{second}\n</answer_2>")
    error = None
    for attempt in range(2):
        try:
            started = time.time()
            r = client.responses.create(
                model=judge, input=prompt, reasoning={"effort": "medium"},
                extra_body={"weflayr": {"call_name": "hn-capsule-judge", "tags": {"item_id": item, "arm": arm}}},
            )
            usage = r.usage.model_dump() if r.usage else {}
            with lock:
                spent += usage.get("cost") or 0
                if spent > args.budget:
                    stop.set()
            m = re.search(r"\{.*\}", r.output_text, re.S)
            verdict = json.loads(m.group(0))
            if any(verdict.get(c) not in ("1", "2", "tie") for c in CRITERIA):
                raise ValueError(f"bad verdict {r.output_text[:120]!r}")
            # Translate positions into who won: "arm", "karpathy" or "tie".
            who = {"1": "karpathy" if karpathy_first else "arm", "2": "arm" if karpathy_first else "karpathy", "tie": "tie"}
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(json.dumps({
                "arm": arm, "item_id": item, "judge": judge, "karpathy_first": karpathy_first,
                **{c: who[verdict[c]] for c in CRITERIA}, "reason": verdict.get("reason", ""),
                "raw": verdict, "usage": usage, "latency_s": round(time.time() - started, 1),
            }, indent=1))
            return None
        except Exception as e:  # noqa: BLE001
            error = f"{arm} {item} {judge}: {type(e).__name__}: {str(e)[:160]}"
    return error


jobs = [(arm, i, d, j) for i, d in sample for arm in args.arms.split(",") for j in JUDGES]
todo = [x for x in jobs if not (Path("runs/judges") / x[0] / x[1] / f"{x[3]}.json").exists()]
print(f"{len(jobs)} judgments, {len(todo)} to run, budget ${args.budget}", flush=True)
done = 0
with ThreadPoolExecutor(args.workers) as pool:
    for err in pool.map(judge_one, todo):
        done += 1
        if err:
            print("  Error:", err, flush=True)
        if done % 100 == 0:
            print(f"  {done}/{len(todo)} spent ${spent:.2f}", flush=True)
if stop.is_set():
    print("STOPPED: budget reached", flush=True)
saved = sum(1 for x in jobs if (Path("runs/judges") / x[0] / x[1] / f"{x[3]}.json").exists())
print(f"saved {saved}/{len(jobs)} judgments, spent this run ${spent:.2f}", flush=True)
