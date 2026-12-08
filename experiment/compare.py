"""Free comparison of every arm with Karpathy's original answers, on the test articles only.

Uses Karpathy's own parser and Hall of Fame formula from pipeline.py. Writes experiment/results.json.
Usage: python experiment/compare.py [--lenient]
--lenient also accepts a "Final grades" heading written "## 5. Final grades" or "5. **Final grades**",
which Karpathy's regex rejects. It only rewrites the heading line; the grade lines are still read by his parser.
It writes experiment/results_lenient.json.
"""
import re
import json
import statistics as st
from collections import Counter, defaultdict
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import pipeline  # noqa: E402

ARMS = ["routed-sq", "routed-sc", "muse-ember", "glm-5.3-flash", "deepseek-v4.1-flash-1017", "gpt-5.1"]
LENIENT = "--lenient" in sys.argv
split = json.load(open("experiment/splits.json"))["articles"]
TEST = {i: a["date"] for i, a in split.items() if a["set"] == "test"}


def authors(comments, out):
    for c in comments:
        out.add(c["author"])
        authors(c.get("children", []), out)
    return out


def load(root):
    """item_id -> (grades, score, text) for the test articles that have an answer under root."""
    out = {}
    for i, date in TEST.items():
        f = Path(root) / date / i / "response.md"
        if f.exists():
            t = f.read_text()
            if LENIENT:
                t = re.sub(r"(?im)^[#\s\d\.\)\*]*Final grades[\*:]*[ \t]*$", "Final grades", t)
            out[i] = (pipeline.parse_grades(t), pipeline.parse_interestingness_score(t), t)
    return out


def hall_of_fame(answers):
    """Karpathy's formula: users with >= 3 grades, ranked by (v*R + 3*C) / (v + 3)."""
    per_user, all_gpas = defaultdict(list), []
    for grades, _, _ in answers.values():
        for user, g in grades.items():
            gpa = pipeline.grade_to_numeric(g["grade"])
            per_user[user].append(gpa)
            all_gpas.append(gpa)
    c = sum(all_gpas) / len(all_gpas)
    rows = [(u, (len(v) * (sum(v) / len(v)) + 3 * c) / (len(v) + 3)) for u, v in per_user.items() if len(v) >= 3]
    rows.sort(key=lambda r: (-r[1], r[0]))
    return [u for u, _ in rows], dict(rows), c, len(all_gpas)


def ranks(values):
    order = sorted(range(len(values)), key=lambda k: values[k])
    r = [0.0] * len(values)
    k = 0
    while k < len(order):
        j = k
        while j + 1 < len(order) and values[order[j + 1]] == values[order[k]]:
            j += 1
        for q in range(k, j + 1):
            r[order[q]] = (k + j) / 2 + 1
        k = j + 1
    return r


def pearson(x, y):
    mx, my = st.mean(x), st.mean(y)
    num = sum((a - mx) * (b - my) for a, b in zip(x, y))
    den = (sum((a - mx) ** 2 for a in x) * sum((b - my) ** 2 for b in y)) ** 0.5
    return num / den if den else float("nan")


def spearman(x, y):
    return pearson(ranks(x), ranks(y))


thread_authors = {i: authors(json.load(open(Path("data") / d / i / "comments.json")), set()) for i, d in TEST.items()}
ref = load("data")
ref_order, ref_w, ref_c, ref_n = hall_of_fame(ref)
results = {"test_articles": len(TEST), "arms": {}}


def describe(name, ans, usage_root=None):
    graded = [i for i in ans if ans[i][0]]
    names = [(i, u) for i in ans for u in ans[i][0]]
    real = sum(u in thread_authors[i] for i, u in names)
    order, w, c, n = hall_of_fame(ans)
    row = {
        "answers": len(ans),
        "answers_with_grades": len(graded),
        "answers_with_score": sum(ans[i][1] is not None for i in ans),
        "grades_total": n,
        "grades_per_answer": n / max(len(ans), 1),
        "names_real_pct": 100 * real / max(len(names), 1),
        "mean_gpa": c,
        "median_chars": st.median(len(ans[i][2]) for i in ans),
        "hall_of_fame_users": len(order),
        "top10": order[:10],
    }
    if name != "karpathy":
        diffs, exact, close, pairs_a, pairs_b, covered, ref_names = [], 0, 0, [], [], 0, 0
        s_a, s_b = [], []
        for i in ref:
            rg = ref[i][0]
            ref_names += len(rg)
            if i not in ans:
                continue
            ag = ans[i][0]
            for u in rg:
                if u in ag:
                    covered += 1
                    a, b = pipeline.grade_to_numeric(ag[u]["grade"]), pipeline.grade_to_numeric(rg[u]["grade"])
                    diffs.append(abs(a - b)); pairs_a.append(a); pairs_b.append(b)
                    exact += ag[u]["grade"].replace("−", "-") == rg[u]["grade"].replace("−", "-")
                    close += abs(a - b) <= 0.41
            if ans[i][1] is not None and ref[i][1] is not None:
                s_a.append(ans[i][1]); s_b.append(ref[i][1])
        common = [u for u in order if u in ref_w]
        row.update({
            "karpathy_graded_names_also_graded_pct": 100 * covered / ref_names,
            "same_user_same_article_pairs": len(diffs),
            "grade_exact_match_pct": 100 * exact / len(diffs),
            "grade_within_one_notch_pct": 100 * close / len(diffs),
            "grade_mean_abs_diff": st.mean(diffs),
            "grade_pearson": pearson(pairs_a, pairs_b),
            "score_mean_abs_diff": st.mean(abs(a - b) for a, b in zip(s_a, s_b)),
            "score_pearson": pearson(s_a, s_b),
            "hof_common_users": len(common),
            "hof_spearman": spearman([w[u] for u in common], [ref_w[u] for u in common]),
            **{f"top{k}_overlap": len(set(order[:k]) & set(ref_order[:k])) for k in (10, 25, 50, 100)},
        })
    if usage_root:
        cost, lat, routes = 0.0, [], Counter()
        for i in ans:
            u = json.load(open(Path(usage_root) / TEST[i] / i / "usage.json"))
            us = u["usage"] or {}
            cost += us.get("cost") or 0
            lat.append(u["latency_s"])
            routes[(u.get("weflayr_deployment") or {}).get("model", "?").split("/")[-1].lower()] += 1
        row.update({"cost_saved_answers": cost, "median_latency_s": st.median(lat), "served_by": dict(routes)})
    results["arms"][name] = row


describe("karpathy", ref)
for arm in ARMS:
    describe(arm, load(f"runs/{arm}/data"), f"runs/{arm}/data")
json.dump(results, open("experiment/results_lenient.json" if LENIENT else "experiment/results.json", "w"), indent=1)

A = results["arms"]
print(f'{"arm":26}{"ans":>5}{"grades":>7}{"score":>6}{"g/ans":>6}{"real%":>7}{"GPA":>6}{"chars":>7}{"cost$":>8}')
for n, r in A.items():
    print(f'{n:26}{r["answers"]:>5}{r["answers_with_grades"]:>7}{r["answers_with_score"]:>6}{r["grades_per_answer"]:>6.1f}{r["names_real_pct"]:>7.1f}{r["mean_gpa"]:>6.2f}{r["median_chars"]:>7.0f}{r.get("cost_saved_answers", float("nan")):>8.2f}')
print(f'\n{"arm":26}{"cover%":>7}{"exact%":>7}{"±1%":>6}{"|d|":>6}{"r":>6}{"sc|d|":>6}{"sc r":>6}{"HoF":>6}{"rho":>6}{"t10":>4}{"t25":>4}{"t50":>4}{"t100":>5}')
for n, r in A.items():
    if n == "karpathy":
        continue
    print(f'{n:26}{r["karpathy_graded_names_also_graded_pct"]:>7.1f}{r["grade_exact_match_pct"]:>7.1f}{r["grade_within_one_notch_pct"]:>6.1f}{r["grade_mean_abs_diff"]:>6.2f}{r["grade_pearson"]:>6.2f}{r["score_mean_abs_diff"]:>6.2f}{r["score_pearson"]:>6.2f}{r["hall_of_fame_users"]:>6}{r["hof_spearman"]:>6.2f}{r["top10_overlap"]:>4}{r["top25_overlap"]:>4}{r["top50_overlap"]:>4}{r["top100_overlap"]:>5}')
print("\nKarpathy HoF users on test set:", A["karpathy"]["hall_of_fame_users"])
for n, r in A.items():
    print(f"{n:26}", ", ".join(r["top10"]))
