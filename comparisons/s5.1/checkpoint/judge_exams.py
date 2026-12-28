from shared_eval import *
import ast, dataclasses, math, httpx, concurrent.futures as cf
from typing import Optional, List
from pydantic import Field, BaseModel

models = {
    "magis": "anthropic/claude-opus-4.6",
    "oab": "openai/gpt-5.2",
    "marca": "openai/gpt-4.1",
}
P = profile()


class Chat:
    roles = ("user", "assistant")

    def __init__(self, *args):
        self.messages = []

    def set_system_message(self, t):
        self.messages = [dict(role="system", content=t)]

    def append_message(self, r, t):
        if t is not None:
            self.messages.append(dict(role=r, content=t))


def native(b):
    home = I / "exams" / b
    env = dict(
        __name__=__name__,
        dataclasses=dataclasses,
        BaseModel=BaseModel,
        Field=Field,
        List=List,
        Optional=Optional,
        print=lambda *a, **kw: None,
        get_conversation_template=Chat,
    )
    for path in ["common.py", "gen_judgment.py"]:
        tree = ast.parse((home / path).read_text())
        tree.body = [
            n
            for n in tree.body
            if (
                isinstance(n, (ast.FunctionDef, ast.ClassDef))
                and n.name
                in [
                    "Judge",
                    "MatchSingle",
                    "ItemEvaluation",
                    "JudgmentResult",
                    "_turn_content",
                    "make_match_single",
                    "run_judge_single_structured",
                ]
            )
            or (
                isinstance(n, ast.Assign)
                and getattr(n.targets[0], "id", "") in ("MAGIS_CATS", "OAB_CATS")
            )
        ]
        exec(compile(tree, str(home / path), "exec"), env)
    refs = {
        d["question_id"]: d
        for d in map(
            json.loads,
            (home / "reference_answer/guidelines.jsonl").read_text().splitlines(),
        )
    }
    assert set(data[b]) == set(refs)
    prompt = next(
        d
        for d in map(
            json.loads, (home / "judge_prompts.jsonl").read_text().splitlines()
        )
        if d["name"] == "single-" + b + "-v2"
    )
    env.update(
        refs={"guidelines": refs}, judge=env["Judge"](models[b], prompt, ref_based=True)
    )
    return env


envs = {b: native(b) for b in N}


def schema(cls):
    s = cls.model_json_schema()

    def strict(v):
        if isinstance(v, list):
            for x in v:
                strict(x)
        elif isinstance(v, dict):
            if v.get("type") == "object":
                v["additionalProperties"] = False
            for x in v.values():
                strict(x)

    strict(s)
    return dict(
        type="json_schema", json_schema=dict(name=cls.__name__, schema=s, strict=True)
    )


def submit(b, messages, cls):
    provider = "Anthropic" if b == "magis" else "OpenAI"
    body = dict(
        model=models[b],
        messages=messages,
        response_format=schema(cls),
        provider=dict(only=[provider], allow_fallbacks=False),
    )
    if b != "marca":
        body.update(temperature=1 if b == "oab" else 0, reasoning=dict(effort="high"))
    digest = sign(body)
    r = httpx.post(
        "https://openrouter.ai/api/v1/chat/completions",
        headers={"Authorization": "Bearer " + os.environ["OPENROUTER_API_KEY"]},
        json=body,
        timeout=httpx.Timeout(1800, connect=25),
    )
    if r.status_code != 200:
        code = None
        try:
            code = int(r.json()["error"]["code"])
        except Exception:
            pass
        record(
            L / "judge-api.jsonl",
            dict(benchmark=b, request=digest, status=r.status_code, code=code),
        )
        r.raise_for_status()
    z = r.json()
    ch = z["choices"][0]
    assert (
        z["model"] == models[b]
        and z["provider"] == provider
        and ch["finish_reason"] == "stop"
    )
    obj = cls.model_validate_json(ch["message"]["content"])
    return obj, dict(
        request=digest,
        model=z["model"],
        provider=provider,
        finish=ch["finish_reason"],
        usage=z["usage"],
        time=now(),
    )


def build(b, k, a):
    q = data[b][k]
    e = envs[b]
    m = p["model"]
    (match,) = e["make_match_single"](
        [q], [m], {m: {k: a}}, e["judge"], ref_answers=e["refs"]
    )
    assert len(match.question["turns"]) == 1 and math.isclose(
        match.question["values"][0], sum(q["values"])
    )
    return match


def evaluate(b, k):
    q = data[b][k]
    a = read(dest("answers", b, k))
    e = envs[b]
    f = dest("grades", b, k)
    if f.exists():
        return
    assert a["question_hash"] == sign(q) and a["profile_hash"] == sign(P)
    match = build(b, k, a)
    assert a["model_id"] == p["model"] and len(a["choices"][0]["turns"]) == len(
        q["turns"]
    )
    score, reported, items, _, _, meta = e["run_judge_single_structured"](
        match.question, match.answer, match.judge, match.ref_answer
    )
    assert items and all(math.isfinite(i["score"]) for i in items)
    parts = dict(result=dict(items=items, total_score=reported), value=sum(q["values"]))
    assert math.isfinite(score) and 0 <= score <= parts["value"]
    freeze(
        f,
        dict(
            benchmark=b,
            id=k,
            question_hash=sign(q),
            answer_hash=sign(a),
            profile_hash=sign(P),
            score=score,
            meta=meta,
            **parts,
        ),
    )


def hook(b):
    def chat(
        model, conv, temperature, max_tokens, response_format, client, reasoning_effort
    ):
        assert model == models[b] and reasoning_effort == "high" and temperature == 0
        obj, meta = submit(b, conv.messages, response_format)
        return obj, None, meta

    return chat


for b, e in envs.items():
    e["chat_completion_openai_structured"] = hook(b)
