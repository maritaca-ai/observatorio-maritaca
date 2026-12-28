from prepare_public import *
import judge_exams as judge
from typing import List
from pydantic import BaseModel
from textwrap import dedent
import statistics, math

B = "marca_public"
conf = read(T / "protocol.json")
jobs = read(T / "jobs.json")
assert sign(jobs) == conf["jobs_hash"] and len(jobs) == 104
assert judge.models["marca"] == conf["judge_route"] == "openai/gpt-4.1"
ev = native_defs(
    C / "eval.py",
    ["CheckItem", "ChecklistScoreList", "evaluate_single_response"],
    dict(
        __name__=__name__,
        BaseModel=BaseModel,
        List=List,
        dedent=dedent,
        print=lambda *args, **kwargs: None,
    ),
)


def evaluate(k):
    q = jobs[k]
    a = read(dest("answers", B, k))
    f = dest("grades", B, k)
    assert (
        a["id"] == k
        and a["question_hash"] == sign(q)
        and a["profile_hash"] == sign(conf)
    )
    if f.exists():
        return
    meta = {}

    def parse(model, messages, response_format):
        assert (
            model == conf["protocol"]["judge"] == "gpt-4.1-2025-04-14"
            and response_format == ev["ChecklistScoreList"]
        )
        parsed, receipt = judge.submit("marca", messages, response_format)
        meta.update(receipt)
        ns = types.SimpleNamespace
        return ns(choices=[ns(message=ns(parsed=parsed))])

    ns = types.SimpleNamespace
    client = ns(beta=ns(chat=ns(completions=ns(parse=parse))))
    result = ev["evaluate_single_response"](
        "marca_" + q["lang"],
        (
            q,
            dict(id=q["id"], response=a["response"]),
            q["criteria"],
            q["category"],
            client,
        ),
    )
    if result is None:
        raise RuntimeError("judge incomplete")
    items = result["judged_checklist"]["check_items"]
    assert sorted(z["item_number"] for z in items) == list(
        range(1, len(q["criteria"]) + 1)
    )
    score = statistics.mean(z["correct"] for z in items)
    assert math.isclose(score, result["percentage_correct"])
    freeze(
        f,
        dict(
            id=k,
            benchmark=B,
            lang=q["lang"],
            question_hash=sign(q),
            profile_hash=sign(conf),
            answer_hash=sign(a),
            score=score,
            result=result["judged_checklist"],
            meta=meta,
        ),
    )
