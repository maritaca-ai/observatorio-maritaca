"""Combine the three separately scored rounds by public case ID. Never select the best score."""

import argparse, json, hashlib
from pathlib import Path
from statistics import fmean

ROOT = Path(__file__).resolve().parents[1]


def read(file):
    return json.loads(file.read_text())


def combine(b, output):
    rows = read(ROOT / "evidence/research.json")[b]
    scores = {}
    for stage in ["initial", "retest", "informed"]:
        folder = output / stage / b / "s51"
        if b == "draco":
            r = read(folder / "judgments/s5-xhigh/summary.json")
            current = {
                i["case_id"]: i["score"]
                for i in r["reports"]
                if i["generator"] == "S5.1"
            }
        else:
            r = read(folder / "results.json")
            current = r["question_scores"]
        cohort = {hashlib.sha256(k.encode()).hexdigest(): v for k, v in current.items()}
        expected = {row["case_sha256"] for row in rows if stage in row}
        if not r["complete"] or set(cohort) != expected:
            raise ValueError(f"Incomplete or unexpected {stage} cohort")
        scores.update(cohort)
    return fmean(scores.values())


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("benchmark", choices=["draco", "researchrubrics"])
    p.add_argument("--output", type=Path, default=ROOT / "runs")
    args = p.parse_args()
    print(args.benchmark, combine(args.benchmark, args.output))
