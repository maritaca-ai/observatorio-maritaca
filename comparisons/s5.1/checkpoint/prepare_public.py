from shared_eval import *
import ast, re, abc, types, concurrent.futures as cf, httpx
from collections import Counter

S = I / "exams"
C = H / "benchmarks/agentico/marca/fork"
Q = S / "marca_data"
T = L / "public"
T.mkdir(exist_ok=True)
manifest = read(Path(__file__).with_name("marca.json"))


def validate():
    assert (
        manifest["sources"]["MARCA"]["commit"]
        == (Q / "commit").read_text().strip()
        == "3c5b07291b14bfa5fc7e45d7712355c508763a80"
    )
    assert len(manifest["files"]) == 45
    for f, sha in manifest["files"].items():
        path = f.removeprefix("sources/MARCA/")
        src = (C if path.endswith(".py") else Q) / path
        assert hashlib.sha256(src.read_bytes()).hexdigest() == sha, path
    assert manifest["protocols"]["marca_public"]["max_iterations"] == 40


def native_defs(f, names, env):
    tree = ast.parse(f.read_text())
    tree.body = [
        node
        for node in tree.body
        if isinstance(node, (ast.ClassDef, ast.FunctionDef)) and node.name in names
    ]
    exec(compile(tree, str(f), "exec"), env)
    return env


class SearchTransport:
    def __init__(self, key):
        self.key = key

    def request(self, method, url, headers, data):
        assert method == "POST" and url in [
            "https://google.serper.dev/search",
            "https://scrape.serper.dev",
        ]
        r = httpx.post(
            url, headers={"X-API-KEY": self.key}, json=json.loads(data), timeout=90
        )
        # The pinned PageScraperTool handles missing pages in its JSON formatter.
        # Keep authentication, quota and service failures visible to the retry loop.
        if url == "https://scrape.serper.dev" and r.status_code in (400, 404, 410, 422):
            body = r.json()
            if (
                isinstance(body, dict)
                and body.get("statusCode") == r.status_code
                and "markdown" not in body
            ):
                return r
        r.raise_for_status()
        return r


class LocalEnv:
    def __init__(self, key):
        self.key = key
        self.environ = self

    def __getitem__(self, item):
        assert item == "SERPER_API_KEY"
        return self.key

    def get(self, item, *args):
        return self[item]

    def getenv(self, item, *args):
        return self[item]


def transport(key):
    return dict(
        abc=abc,
        re=re,
        json=json,
        time=time,
        requests=SearchTransport(key),
        os=LocalEnv(key),
        print=lambda *args, **kwargs: None,
    )


def main():
    validate()
    env = native_defs(
        C / "eval.py",
        ["load_all_categories", "check_if_all_checklists_are_present"],
        dict(os=os, json=json),
    )
    os.chdir(Q)
    datasets = {
        lang: env["load_all_categories"]("marca_" + lang) for lang in ["pt", "en"]
    }
    items = {}
    for lang, v in datasets.items():
        for cat, c in sorted(v.items()):
            for q in c["questions"]:
                for tag in q["checklist"]:
                    for x in c["checklists"][tag.lower()]:
                        if not isinstance(x, str):
                            items[sign(x)] = x
    counts = read(Path(__file__).with_name("marca_counts.json"))
    assert set(counts) == set(items)

    def resolve(pair):
        digest, check = pair
        assert check["class"] == "ScholarCitationChecklist"
        params = check["parameters"]
        name = params["name"]
        values = iter(counts[digest])
        checks = [
            f"The report must mention that the author {name} has {next(values)} citations."
        ]
        for flag, label in [("include_h_index", "h"), ("include_i10_index", "i10")]:
            if params.get(flag, True):
                checks.append(
                    f"The report must mention that the author {name} has an {label}-index of {next(values)}."
                )
        assert not list(values)
        freeze(
            T / "dynamic" / (digest + ".json"), dict(checks=checks, item_hash=digest)
        )

    with cf.ThreadPoolExecutor(5) as pool:
        list(pool.map(resolve, items.items()))
    out = {}
    for lang, v in datasets.items():
        for cat, c in sorted(v.items()):
            for q in c["questions"]:
                k = lang + "-" + q["id"]
                assert k not in out and Path(k).name == k
                checks = []
                for tag in q["checklist"]:
                    for x in c["checklists"][tag.lower()]:
                        if isinstance(x, str):
                            checks.append(x)
                        else:
                            checks.extend(
                                read(T / "dynamic" / (sign(x) + ".json"))["checks"]
                            )
                assert checks
                out[k] = dict(q, criteria=checks, category=cat, lang=lang)
    assert Counter(q["lang"] for q in out.values()) == dict(pt=52, en=52)
    freeze(T / "jobs.json", out)
    model = profile()
    profile_out = {
        k: model[k] for k in ("precision", "context", "model", "template", "max_tokens")
    }
    profile_out.update(
        benchmark="marca_public",
        sampling=dict(model["sampling"], temperature=1.0),
        observatory_commit="59f5f6a97ae761266baab21d7defd1aaca34b347",
        data_commit=manifest["sources"]["MARCA"]["commit"],
        jobs_hash=sign(out),
        protocol=manifest["protocols"]["marca_public"],
        judge_route="openai/gpt-4.1",
        dynamic_checks=len(items),
        verified_source_files=len(manifest["files"]),
        reference="public-20261201-s5-xhigh-marca_public",
    )
    freeze(T / "protocol.json", profile_out)
    if sign(out) != conf["benchmarks"]["marca_public"]["input_sha256"]:
        raise ValueError("MARCA input mismatch")
    print(
        "verified sources",
        len(manifest["files"]),
        "questions",
        len(out),
        "dynamic",
        len(items),
        "checks",
        sum(len(q["criteria"]) for q in out.values()),
    )


if __name__ == "__main__":
    try:
        main()
    except Exception as ex:
        print(failure(ex))
        sys.exit(1)
