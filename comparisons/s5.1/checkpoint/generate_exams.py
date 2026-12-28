from shared_eval import *
import uuid

P = profile()


def generate(b, k, turn, msg, tools=None):
    body = dict(
        model=p["model"],
        messages=msg,
        chat_template_kwargs=p["template"],
        max_tokens=65536,
        **dict(p["sampling"], temperature=P["temperature"][b]),
    )
    if tools:
        body["tools"] = tools
    digest = sign(body)
    root = L / "receipts" / b / str(k) / str(turn)
    fn = root / "ok.json"
    if fn.exists():
        r = read(fn)
        assert (
            r["request"] == digest
            and r["model"] == p["model"]
            and r["effort"] == "xhigh"
        )
        return r
    for _ in range(3):
        item = ask(body)
        ch = item["choices"][0]
        message = ch["message"]
        if (
            ch["finish_reason"] == "stop" and (message.get("content") or "").strip()
        ) or (
            tools and ch["finish_reason"] == "tool_calls" and message.get("tool_calls")
        ):
            result = dict(
                model=p["model"],
                benchmark=b,
                request=digest,
                turn=turn,
                effort="xhigh",
                finish=ch["finish_reason"],
                usage=item["usage"],
                message=message,
            )
            freeze(fn, result)
            return result
    raise RuntimeError("Incomplete after three attempts")


def exam(b, k, q):
    msgs = [dict(role="system", content=q["system"])] if q.get("system") else []
    turns = []
    for i, prompt in enumerate(q["turns"]):
        if i == 0:
            if "statement" in q:
                prompt = q["statement"] + "\n" + prompt
            if b == "magis" and "rows" in q:
                prompt += f"\n\nMáximo de {q['rows']} linhas."
        msgs.append(dict(role="user", content=prompt))
        row = generate(b, k, i, msgs)
        content = row["message"]["content"]
        msgs.append(dict(role="assistant", content=content))
        turns.append(dict(content=content, usage=row["usage"]))
    return dict(
        question_id=k,
        answer_id=uuid.uuid4().hex,
        model_id=p["model"],
        choices=[dict(index=0, turns=turns)],
        tstamp=time.time(),
    )


def one(b, k):
    f = dest("answers", b, k)
    if f.exists():
        return
    q = data[b][k]
    a = exam(b, k, q)
    freeze(f, dict(a, question_hash=sign(q), profile_hash=sign(P)))
