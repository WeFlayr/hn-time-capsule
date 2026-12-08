"""Create runs/<arm>/data from Karpathy's data/ tree: same inputs, no model output.

Usage: python experiment/prepare_run.py <arm> [--ids FILE]
Copies frontpage.json and, per article, meta.json, article.txt, article_error.txt and comments.json.
prompt.md is copied only for the articles listed in FILE (default: experiment/test_ids.txt),
so the analyze stage answers exactly those. response.md, grades.json and score.json are never copied.
"""
import argparse
import shutil
from pathlib import Path

INPUT_FILES = ["meta.json", "article.txt", "article_error.txt", "comments.json"]

parser = argparse.ArgumentParser()
parser.add_argument("arm")
parser.add_argument("--ids", default="experiment/test_ids.txt")
parser.add_argument("--source", default="data")
args = parser.parse_args()

ids = set(Path(args.ids).read_text().split())
dest_root = Path("runs") / args.arm / "data"
prompts = 0
for date_dir in sorted(Path(args.source).iterdir()):
    if not date_dir.is_dir():
        continue
    dest_date = dest_root / date_dir.name
    dest_date.mkdir(parents=True, exist_ok=True)
    shutil.copy2(date_dir / "frontpage.json", dest_date / "frontpage.json")
    for article_dir in sorted(date_dir.iterdir()):
        if not article_dir.is_dir():
            continue
        dest = dest_date / article_dir.name
        dest.mkdir(exist_ok=True)
        for name in INPUT_FILES:
            if (article_dir / name).exists():
                shutil.copy2(article_dir / name, dest / name)
        if article_dir.name in ids:
            shutil.copy2(article_dir / "prompt.md", dest / "prompt.md")
            prompts += 1
print(f"runs/{args.arm}/data ready: {prompts} prompts to analyze")
