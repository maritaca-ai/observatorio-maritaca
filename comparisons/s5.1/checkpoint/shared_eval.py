from shared import *

N = {"magis": 74, "oab": 210}


def sign(obj):
    return hashlib.sha256(
        json.dumps(
            obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")
        ).encode()
    ).hexdigest()


def load():
    d = {}
    for b in ("magis", "oab"):
        data = [
            json.loads(t)
            for t in (I / "exams" / b / "question.jsonl").read_text().splitlines()
        ]
        d[b] = {q["question_id"]: q for q in data}
        assert len(data) == len(d[b]) == N[b]
    for b in d:
        spec = conf["benchmarks"]["oab_bench_full" if b == "oab" else "magis_bench"]
        assert sign(d[b]) == spec["input_sha256"]
        assert (I / "exams" / b / "commit").read_text().strip() == spec[
            "upstream_revision"
        ]
        assert all(Path(str(k)).name == str(k) for k in d[b])
    return d


data = load()


def dest(kind, b, k):
    return L / kind / b / (str(k) + ".json")


def profile():
    return dict(
        precision="BF16",
        context=1000000,
        model=p["model"],
        template=p["template"],
        sampling=p["sampling"],
        max_tokens=65536,
        temperature={"magis": 0.7, "oab": 0.7},
        totals=N,
        digests={b: sign(v) for b, v in data.items()},
    )
