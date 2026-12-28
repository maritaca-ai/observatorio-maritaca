from shared import *
import concurrent.futures, shutil
from s5_nano import rebuild_exams
from s5_nano import prepare, remaining_inputs


def exams():
    rebuild_exams.rebuild_bluex(I)
    rebuild_exams.rebuild_enem(I)
    for b, file, sha in [
        (
            "enem_vl",
            "enem_vl_2020_2025_text.jsonl",
            "8a8b1b4db2ed4231e9eeb95108f1d25a5c4c644cf81d95efdbdac38ae3c63981",
        ),
        (
            "bluex_v2",
            "bluex_v2_text.jsonl",
            "3bdd4f2d5ff8d016ec55d3aa8bc909dc0c00a8a78a0cbc165dc3b2df955b98a9",
        ),
    ]:
        src = I / "sources/maritaca-utils/benchmarks" / (b + "_bench") / "data" / file
        assert prepare.sha(src) == sha
        dest = I / b
        dest.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(src, dest / file)
    prepare.fetch(
        "https://raw.githubusercontent.com/H2IA/ENADE-QA/91674bb98f2e04f812b7c157e81362950e0f9eca/enade_mcqa_hf/data/enade_mcqa_unique_clean.jsonl",
        I / "enade_qa/enade_qa.jsonl",
        "6afd6945a3f71d637515020f8d067519f7fa5b8f70b7dcb9895b43ad506caec4",
    )


def bro():
    import pandas as pd

    r = I / "pt"
    lock = json.loads((H / "locks/pt-inputs.json").read_text())
    jobs = []
    for name, h in lock["files"].items():
        if not name.startswith(("sources/PoETaV2/", "data/broverbs/data/")):
            continue
        _, group, tail = name.split("/", 2)
        local = H / "benchmarks/brasil_especifico/broverbs/fork/upstream" / tail
        dest = r / name
        if local.exists() and group == "PoETaV2":
            assert prepare.sha(local) == h
            dest.parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(local, dest)
            continue
        src = lock["sources"][group]
        base = src["url"]
        rev = src["revision"]
        url = (
            base.replace("https://github.com/", "https://raw.githubusercontent.com/")
            + "/"
            + rev
            + "/"
            + tail
            if group == "PoETaV2"
            else base + "/resolve/" + rev + "/" + tail
        )
        jobs.append((url, dest, h))
    with concurrent.futures.ThreadPoolExecutor(6) as ex:
        list(ex.map(lambda j: prepare.fetch(*j), jobs))
    n = prepare.module(H / "src/s5_nano/engines/pt_native.py", "pt_native")
    n.R = r
    n.POETA = r / "sources/PoETaV2"
    p = prepare.module(H / "src/s5_nano/engines/prepare_pt.py", "prep_pt")
    p.R = r
    native = n.load()
    src = (H / "src/s5_nano/engines/prepare_pt.py").read_text()
    import textwrap

    exec(
        textwrap.dedent(
            src[src.index("    bro_rows = []") : src.index("    class LocalAssin")]
        ),
        dict(vars(p), native=native),
    )
    assert (
        prepare.sha(r / "cases/broverbs.json") == lock["files"]["cases/broverbs.json"]
    )


def legal():
    for key in ["oab", "magis"]:
        source = H / "benchmarks/juridico" / (key + "_bench")
        lock = read(source / "upstream.lock.json")
        dest = I / "exams" / key
        dest.mkdir(exist_ok=True, parents=True)
        for f in ("common.py", "gen_judgment.py"):
            shutil.copyfile(source / "fork" / f, dest / f)
        for name, item in lock["runtime_inputs"].items():
            rel = name.removeprefix("data/").removeprefix(key + "_bench/")
            prepare.fetch(item["url"], dest / rel, item["sha256"])
        (dest / "commit").write_text(lock["sources"][0]["revision"])


def marca():
    m = read(Path(__file__).with_name("marca.json"))
    rev = m["sources"]["MARCA"]["commit"]
    q = I / "exams/marca_data"
    for name, digest in m["files"].items():
        if name.endswith(".py"):
            continue
        path = name.removeprefix("sources/MARCA/")
        prepare.fetch(
            f"https://raw.githubusercontent.com/maritaca-ai/MARCA/{rev}/{path}",
            q / path,
            digest,
        )
    (q / "commit").write_text(rev)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("group", choices=["six", "legal", "marca"])
    group = parser.parse_args().group
    if group == "six":
        exams()
        bro()
        remaining_inputs.prepare("conduta_bench", I)
        prepare.prepare_prosa(I / "prosa")
    elif group == "legal":
        legal()
    else:
        marca()
