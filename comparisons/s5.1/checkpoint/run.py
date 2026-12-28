"""Generate and grade one checkpoint cohort. Run inputs.py before preparation."""

from argparse import ArgumentParser
from statistics import fmean
from collections import defaultdict
from shared import conf, read


def run(b, phase):
    if b not in ("magis_bench", "oab_bench_full", "marca_public"):
        import pt_tasks

        return pt_tasks.run(b, phase)
    from shared_eval import data, dest, sign

    if b == "marca_public":
        import prepare_public as m

        if phase == "prepare":
            return m.main()
        jobs = read(m.T / "jobs.json")
        if phase == "generate":
            import generate_public as gen

            gen.start()
            for k in jobs:
                gen.one(k)
            return
        if phase == "judge":
            import judge_public as judge

            for k in jobs:
                judge.evaluate(k)
        groups = defaultdict(list)
        for k, q in jobs.items():
            g = read(dest("grades", b, k))
            assert g["question_hash"] == sign(q) and g["answer_hash"] == sign(
                read(dest("answers", b, k))
            )
            groups[q["lang"]].append(g["score"])
        assert {k: len(v) for k, v in groups.items()} == dict(pt=52, en=52)
        print(b, 100 * fmean(fmean(v) for v in groups.values()))
        return
    import generate_exams, judge_exams

    key = b.split("_")[0]
    if phase == "prepare":
        print(key, len(data[key]))
        return
    if phase == "generate":
        for k in data[key]:
            generate_exams.one(key, k)
        return
    groups = defaultdict(float)
    for k, q in data[key].items():
        if phase == "judge":
            judge_exams.evaluate(key, k)
        grade = read(dest("grades", key, k))
        assert grade["answer_hash"] == sign(read(dest("answers", key, k))) and grade[
            "question_hash"
        ] == sign(q)
        groups[k.rsplit("_", 2)[0]] += grade["score"]
    assert len(groups) == {"oab": 42, "magis": 24}[key]
    print(b, 10 * fmean(groups.values()))


if __name__ == "__main__":
    ap = ArgumentParser(description=__doc__)
    ap.add_argument(
        "benchmark", choices=[k for k, v in conf["benchmarks"].items() if "path" in v]
    )
    ap.add_argument("phase", choices=["prepare", "generate", "judge", "score"])
    args = ap.parse_args()
    run(args.benchmark, args.phase)
