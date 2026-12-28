from shared import *
import statistics, math, ast, re
from s5_nano import prepare, remaining_conduta, bluex_criteria
from s5_nano.engines.prosa import worker as prosa
from s5_nano.engines import pt_native


def sign(x):
    return hashlib.sha256(
        json.dumps(x, ensure_ascii=False, sort_keys=True).encode()
    ).hexdigest()


def loadrows(p):
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()]


def dest(b, what, q):
    return R / b / what / (hashlib.sha256(str(q).encode()).hexdigest()[:32] + ".json")


N = dict(
    enade_qa=716,
    enem_vl=1988,
    broverbs=1158,
    conduta_bench=140,
    bluex_v2=395,
    prosa_pt=1000,
)


def load():
    global \
        mc, \
        blue, \
        native, \
        cond, \
        providers, \
        rubrics, \
        settings, \
        grading, \
        scoring, \
        conversation, \
        protop
    data = {}
    mc = {}
    for b in ["enade_qa", "enem_vl", "bluex_v2"]:
        code = H / "benchmarks/provas" / b / "fork/native.py"
        sys.path.insert(0, str(code.parent))
        m = prepare.module(code, "official_" + b)
        (f,) = (I / b).glob("*.jsonl")
        assert prepare.sha(f) == m.DATA_SHA256
        m.DATA_CACHE = m.DATA_FILE = str(f)
        rows = m.load_questions()
        if b == "bluex_v2":
            blue = m
            assert len(rows) == 173 and bluex_criteria.REVISION == "criterion-ids-v2"
            data[b] = [
                (x["id"], (q, i)) for q in rows for i, x in enumerate(q["subquestions"])
            ]
        else:
            mc[b] = m
            data[b] = [(q["id"], q) for q in rows]
    pt_native.R = I / "pt"
    pt_native.POETA = pt_native.R / "sources/PoETaV2"
    native = pt_native.load()
    bro = I / "pt/cases/broverbs.json"
    assert (
        prepare.sha(bro)
        == read(H / "locks/pt-inputs.json")["files"]["cases/broverbs.json"]
    )
    data["broverbs"] = [(q["id"], q) for q in read(bro)]
    c = I / "remaining/conduta_bench"
    providers, cond = remaining_conduta.native_modules(c / "sources")
    settings = read(c / "manifest.json")["protocol"]["judge"]
    rubrics = {q["id"]: q for q in loadrows(c / "inputs/data/rubrics.jsonl")}
    data["conduta_bench"] = [(q["id"], q) for q in loadrows(c / "data/selected.jsonl")]
    assert (
        len(rubrics) == 715
        and len({q["guideline_id"] for k, q in data["conduta_bench"]}) == 14
    )
    sp = I / "prosa/sources/Prosa"
    grading, scoring, conversation, loaders = prosa.native(sp)
    protop = read(I / "prosa/manifest.json")["protocol"]
    qs = loaders.load_prosa_questions(
        str(sp / "Prosa-benchmark/prosa/data/prosa/question.jsonl")
    )
    prosa.validate_questions(qs, grading, conversation)
    data["prosa_pt"] = [(q["conversation_hash"], q) for q in qs]
    for b, rows in data.items():
        assert len(rows) == len(set(str(k) for k, q in rows)) == N[b], b
    return data


data = load()


def messages(b, q, history=None):
    if b in mc:
        return mc[b].build_messages(q)
    if b == "prosa_pt":
        return prosa.messages(q, conversation)
    if b == "broverbs":
        return q["messages"]
    if b == "conduta_bench":
        text = q["scenario"] + "\n\n" + q["question"]
    if b == "bluex_v2":
        item, i = q
        s = item["subquestions"][i]
        lines = []
        for prev in item["subquestions"][:i]:
            row = read(dest(b, "answers", prev["id"]))
            lines.extend(
                [
                    f"Item {prev['label']}: {prev['text']}",
                    f"Resposta dada para o item {prev['label']}: {row['content'] or '(nao disponivel)'}",
                ]
            )
        text = blue.build_inference_prompt(
            item["question_text"], "\n\n".join(lines), s["label"], s["text"]
        )
    return [dict(role="user", content=text)]


def objective(b, q, text):
    if b == "broverbs":
        pred = extract_choice(text)
        gold = q["doc"]["gold"]
        return dict(correct=pred == gold, prediction=pred, gold=gold)
    m = mc[b]
    prediction = (
        m.extract_answer(text, "ABCDE"[: len(q["options"])])
        if b == "enade_qa"
        else m.extract_answer(text)
    )
    gold = q["answer"] if b == "enade_qa" else q["resposta"]
    return dict(
        correct=prediction == gold,
        unknown=prediction is None,
        prediction=prediction,
        gold=gold,
    )


def load_choice():
    src = prepare.fetch(
        "https://raw.githubusercontent.com/PoETaV2/PoETaV2/f9d8eb0211ed2281f5acdff0e909d8434908c9ba/lm_eval/tasks/big_bench/bigbench_tasks.py",
        I / "choice.py",
        "bfe2b7286badb0df8257dfe80d3d320542034b3be3dd1c3f360a81e4bc58b570",
    )
    cls = next(
        x
        for x in ast.parse(src.read_text()).body
        if isinstance(x, ast.ClassDef) and x.name == "_BroverbsTaskGreedy"
    )
    fn = next(
        x
        for x in cls.body
        if isinstance(x, ast.FunctionDef) and x.name == "_extract_choice"
    )
    fn.decorator_list = []
    env = {"re": re}
    exec(compile(ast.Module(body=[fn], type_ignores=[]), str(src), "exec"), env)
    return env["_extract_choice"]


for key, rows in data.items():
    if sign(rows) != conf["benchmarks"][key]["input_sha256"]:
        raise ValueError("Input mismatch " + key)


def generate(b, k, q):
    f = dest(b, "answers", k)
    body = dict(
        model=p["model"],
        chat_template_kwargs=p["template"],
        max_tokens=65536,
        stream=False,
        **p["sampling"],
        messages=messages(b, q),
    )
    if f.exists():
        assert read(f)["sha256"] == sign(body)
        return
    item = ask(body)
    c = item["choices"][0]
    assert c["finish_reason"] in ("length", "stop")
    text = c["message"].get("content") or ""
    row = dict(
        benchmark=b,
        id=k,
        sha256=sign(body),
        content=text,
        finish=c["finish_reason"],
        served=item["model"],
        usage=item["usage"],
        effort="xhigh",
    )
    if b in ("broverbs", "enade_qa", "enem_vl"):
        row["result"] = objective(b, q, text)
    freeze(f, row)


import openai
from types import SimpleNamespace


class DirectGPT:
    def __init__(self, auth):
        self.chat = self.completions = self
        self.client = httpx.Client(
            headers={"Authorization": "Bearer " + auth},
            timeout=700,
            follow_redirects=False,
        )

    def create(self, **args):
        assert (
            args["model"] == "gpt-4.1-2025-04-14"
            and args["temperature"] == 0
            and args["max_tokens"] == 4096
        )
        body = dict(
            args,
            model="openai/gpt-4.1",
            provider={"only": ["OpenAI"], "allow_fallbacks": False},
        )
        r = self.client.post("https://openrouter.ai/api/v1/chat/completions", json=body)
        r.raise_for_status()
        d = r.json()
        assert d["model"] == body["model"] and d["provider"].lower() == "openai"
        return SimpleNamespace(model_dump=lambda **kwargs: d)


def judge(b, k, q):
    x = read(dest(b, "answers", k))
    assert x["effort"] == "xhigh" and x["id"] == k
    txt = x["content"]
    v = {}
    if b == "conduta_bench":
        rubric = rubrics[k]
        ms = cond.request(q, rubric, txt, settings["model"])["messages"]
        body = providers.prepare(
            "maritaca",
            settings["model"],
            ms,
            settings["max_tokens"],
            settings["temperature"],
        )["body"]
        assert (
            body["model"] == "sabia-4-thinking"
            and body["temperature"] == 0
            and body["max_tokens"] == 8000
            and body["service_tier"] == "auto"
        )
        tier = body.pop("service_tier")
        raw = api.chat.completions.create(
            **body, extra_body={"service_tier": tier}
        ).model_dump(mode="json")
        assert raw["model"] == "sabia-4-thinking"
        out = providers.extract("maritaca", raw)["text"]
        hits = cond.parse_judgment(out, len(rubric["criteria"]))
        v = dict(
            id=k,
            guideline_id=q["guideline_id"],
            metrics=cond.score(rubric["criteria"], hits),
            hits=hits,
            judge=raw["model"],
            usage=raw.get("usage"),
            text=out,
        )
    elif b == "bluex_v2":
        ques, i = q
        sub = ques["subquestions"][i]
        item = dict(
            question=ques,
            sub=sub,
            prompt=messages(b, q)[0]["content"],
            response=txt,
            finish_reason=x["finish"],
            error=None,
        )
        v = bluex_criteria.judge_item(
            item,
            client=api,
            model_name=p["model"],
            prompt_builder=blue.build_evaluation_prompt,
            instructions=blue.JUDGE_INSTRUCTIONS,
            schema=blue.EVALUATION_SCHEMA,
        )
        if v.get("judge_error"):
            raise RuntimeError("BLUEX rubric response invalid")
        assert v["id"] == k and 0 <= v["score"] <= 10
        if txt.strip():
            assert len(v["criteria_checks"]) == len(sub["criteria"])
    elif b == "prosa_pt":
        assert not q["question_excluded"]
        v = prosa.judgment(q, x, grading, gpt, R / b / "official", protop)
        assert v["conversation_hash"] == k
    else:
        raise ValueError()
    v["answer_sha256"] = sign(x)
    save(dest(b, "judgments", k), v)
    return True


def summarize(b):
    answers = {
        k: read(dest(b, "answers", k))
        for k, q in data[b]
        if dest(b, "answers", k).exists()
    }
    valid = [k for k, q in data[b] if b != "prosa_pt" or not q["question_excluded"]]
    grade = b in ("prosa_pt", "conduta_bench", "bluex_v2")
    verdicts = (
        [
            read(dest(b, "judgments", k))
            for k in valid
            if dest(b, "judgments", k).exists()
        ]
        if grade
        else []
    )
    n = len(verdicts) if grade else len(answers)
    result = dict(
        total=N[b],
        generated=len(answers),
        scored=n,
        eligible=len(valid),
        complete=False,
        score=None,
        partial=None,
        exhausted=sum(v["finish"] == "length" for v in answers.values()),
        empty=sum(not v["content"].strip() for v in answers.values()),
    )
    if len(answers):
        result["input_tokens"] = sum(
            v["usage"]["prompt_tokens"] for v in answers.values()
        )
        result["output_tokens"] = sum(
            v["usage"]["completion_tokens"] for v in answers.values()
        )
    if not n:
        return result
    if b in ("enade_qa", "enem_vl", "broverbs"):
        rs = [v["result"] for v in answers.values()]
        result["correct"] = sum(r["correct"] for r in rs)
        score = 100 * result["correct"] / n
        if b != "broverbs":
            result["unknown"] = sum(r["unknown"] for r in rs)
    elif b == "conduta_bench":
        d = cond.summarize(verdicts)
        score = d["overall"]["score"]
        result["guidelines"] = d["by_guideline"]
    elif b == "bluex_v2":
        score = statistics.mean(v["score"] for v in verdicts) * 10
        result["questions"] = 173
    elif b == "prosa_pt":
        by_key = {v["conversation_hash"]: v for v in verdicts}
        qs = [q for k, q in data[b] if k in by_key]
        m = prosa.aggregate(qs, verdicts, scoring)
        score = m["score"]
        result["rubrics"] = m
    if n == len(valid) and len(answers) == N[b]:
        if grade:
            assert all(
                v["answer_sha256"] == sign(answers[k]) for k, v in zip(valid, verdicts)
            )
        if b == "prosa_pt":
            assert m["eligible_rubrics"] == 8408 and n == 981
        result.update(complete=True, score=score)
    else:
        result.update(partial=score)
    return result


def run(b, phase):
    global gpt, api, extract_choice
    if phase == "prepare":
        if b == "broverbs":
            load_choice()
        print(b, len(data[b]))
        return
    if phase == "generate":
        if b == "broverbs":
            extract_choice = load_choice()
        for k, q in data[b]:
            generate(b, k, q)
        return
    if phase == "judge" and b in ("prosa_pt", "conduta_bench", "bluex_v2"):
        if b == "prosa_pt":
            gpt = DirectGPT(os.environ["OPENROUTER_API_KEY"])
        else:
            api = openai.OpenAI(
                api_key=os.environ["MARITACA_API_KEY"],
                base_url="https://chat.maritaca.ai/api",
                timeout=1000,
                max_retries=0,
            )
        for k, q in data[b]:
            if b == "prosa_pt" and q["question_excluded"]:
                continue
            if not dest(b, "judgments", k).exists():
                judge(b, k, q)
    result = summarize(b)
    if not result["complete"]:
        raise ValueError("Incomplete cohort")
    print(b, result["score"])
