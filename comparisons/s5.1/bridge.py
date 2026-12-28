import re, os, asyncio, json, time
from collections import OrderedDict
from pathlib import Path
import httpx, uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, StreamingResponse

MODELS = {
    "agent51": (
        "MARITACA_API_KEY",
        "https://chat.maritaca.ai/api",
        "S5.1",
        "xhigh",
        19853,
    ),
    "judge": (
        "OPENROUTER_API_KEY",
        "https://openrouter.ai/api/v1",
        "deepseek/deepseek-v4.1-flash",
        None,
        19852,
    ),
}


def clean(role, p):
    _, _, model, effort, _ = MODELS[role]
    if role == "coding":
        if p.get("model") not in ("s51", "S5.1"):
            raise ValueError("Unexpected agent")
        p = {k: v for k, v in p.items() if k in ("messages", "tools", "tool_choice")}
        p.update(model=model, presence_penalty=1.5)
        for msg in p["messages"]:
            if msg["role"] == "assistant":
                for key in ("reasoning", "reasoning_details", "reasoning_content"):
                    msg.pop(key, None)
    if (
        p.get("model") != model
        or not isinstance(p.get("messages"), list)
        or not p["messages"]
    ):
        raise ValueError("Wrong model or missing messages")
    if any(t.get("type") != "function" for t in p.get("tools") or []):
        raise ValueError("Only function tools are allowed")
    fields = "messages tools tool_choice parallel_tool_calls response_format stop max_tokens temperature top_p seed frequency_penalty presence_penalty".split()
    q = {k: p[k] for k in fields if k in p}
    q.update(model=model, stream=False)
    if role != "judge":
        q.update(reasoning_effort=effort, max_tokens=65536)
    else:
        q.update(temperature=0.1)
        if "max_completion_tokens" in p:
            q["max_tokens"] = p["max_completion_tokens"]
    if role == "coding":
        q.update(thinking_token_budget=-1)
    return q


def bridge(role, client):
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    model = MODELS[role][2]
    limiter = asyncio.Semaphore(10 if role != "judge" else 16)
    history = OrderedDict()

    def sig(m):
        return tuple(t["id"] for t in m.get("tool_calls") or [])

    alias = "s51" if role == "coding" else model
    prefix = "/{trial}" if role == "coding" else ""

    def receipt(trial, **data):
        if role != "coding":
            return
        folder = Path(
            os.environ.get(
                "S51_RECEIPTS", Path(__file__).resolve().parent / "runs/receipts"
            )
        )
        folder.mkdir(exist_ok=True, parents=True)
        with (folder / (trial + ".jsonl")).open("a") as stream:
            stream.write(json.dumps(data) + "\n")

    @app.get(prefix + "/v1/models")
    async def models():
        return {"object": "list", "data": [{"id": alias, "object": "model"}]}

    @app.post(prefix + "/v1/chat/completions")
    async def chat(request: Request):
        trial = request.path_params.get("trial", "")
        if role == "coding" and not re.fullmatch(r"[0-9a-f]{32}", trial):
            return JSONResponse({}, 404)
        try:
            p = await request.json()
            q = clean(role, p)
            if role != "judge":
                for m in q["messages"]:
                    if (
                        m.get("role") == "assistant"
                        and (s := (trial, sig(m))) in history
                    ):
                        m["reasoning_content"] = history[s]
        except Exception:
            return JSONResponse({"error": {"message": "Rejected request"}}, 400)
        async with limiter:
            try:
                start = time.monotonic()
                for retry in range(4):
                    try:
                        r = await client.post("/chat/completions", json=q)
                        if (
                            r.status_code not in (429, 500, 502, 503, 504, 529)
                            or retry == 3
                        ):
                            break
                    except httpx.TransportError:
                        if retry == 3:
                            raise
                    await asyncio.sleep(3 * 2**retry)
                if not r.is_success:
                    receipt(trial, status=r.status_code)
                    print(
                        role,
                        "upstream HTTP",
                        r.status_code,
                        "stream",
                        p.get("stream"),
                        "messages",
                        len(q["messages"]),
                        "tools",
                        len(q.get("tools") or []),
                        "fields",
                        sorted(q.keys()),
                        flush=True,
                    )
                    return JSONResponse(
                        {"error": {"message": "Upstream HTTP " + str(r.status_code)}},
                        r.status_code,
                    )
                data = r.json()
                if not (
                    data["model"] == model
                    or (role == "judge" and data["model"].startswith(model + "-"))
                ):
                    raise ValueError("Unexpected response model")
                c = data["choices"][0]
                m = c["message"]
                usage = data.get("usage") or {}
                finish = c.get("finish_reason")
                if m.get("refusal"):
                    finish = "content_filter"
                elif (
                    finish == "stop"
                    and not (m.get("content") or "").strip()
                    and not m.get("tool_calls")
                ):
                    finish = "empty"
                receipt(
                    trial,
                    status=200,
                    finish=finish,
                    input=usage.get("prompt_tokens", 0),
                    output=usage.get("completion_tokens", 0),
                )
                print(
                    json.dumps(
                        dict(
                            ts=int(time.time()),
                            role=role,
                            model=data["model"],
                            seconds=round(time.monotonic() - start, 1),
                            status=r.status_code,
                            retries=retry,
                            finish=c.get("finish_reason"),
                            input=usage.get("prompt_tokens", 0),
                            cache=(usage.get("prompt_tokens_details") or {}).get(
                                "cached_tokens", 0
                            ),
                            output=usage.get("completion_tokens", 0),
                            cost=usage.get("cost"),
                        )
                    ),
                    flush=True,
                )
                if (
                    role != "judge"
                    and sig(m)
                    and (m.get("reasoning_content") or m.get("reasoning"))
                ):
                    history[trial, sig(m)] = m.get("reasoning_content") or m.get(
                        "reasoning"
                    )
                    if len(history) > 4096:
                        history.popitem(last=False)
            except Exception as exc:
                receipt(trial, status=502)
                print(role, type(exc).__name__, flush=True)
                return JSONResponse(
                    {"error": {"message": "Provider transport or response error"}}, 502
                )
        data["model"] = alias
        if not p.get("stream"):
            return JSONResponse(data)

        async def events():
            base = dict(
                id=data.get("id", "chatcmpl-apex"),
                object="chat.completion.chunk",
                created=data.get("created", int(time.time())),
                model=data["model"],
            )
            delta = {
                k: m[k]
                for k in (
                    "content",
                    "role",
                    "reasoning_content",
                    "reasoning",
                    "refusal",
                )
                if m.get(k) is not None
                and (role != "coding" or k in ("content", "role"))
            }
            if m.get("tool_calls"):
                delta["tool_calls"] = [
                    {**tc, "index": i} for i, tc in enumerate(m["tool_calls"])
                ]
            for d, finish in [(delta, None), ({}, c.get("finish_reason") or "stop")]:
                event = {
                    **base,
                    "choices": [dict(index=0, delta=d, finish_reason=finish)],
                }
                if finish:
                    event["usage"] = data.get("usage")
                yield "data: " + json.dumps(event) + "\n\n"
            yield "data: [DONE]\n\n"

        return StreamingResponse(events(), media_type="text/event-stream")

    return app


MODELS["coding"] = (*MODELS["agent51"][:4], 19854)


async def main():
    os.umask(0o077)
    import argparse, os

    parser = argparse.ArgumentParser(
        description="Local bridge. Forward only from the isolated benchmark worker."
    )
    parser.add_argument("role", choices=MODELS)
    args = parser.parse_args()
    var, url, _, _, port = MODELS[args.role]
    async with httpx.AsyncClient(
        base_url=url,
        headers={"Authorization": "Bearer " + os.environ[var]},
        timeout=1800,
        trust_env=False,
    ) as client:
        cfg = uvicorn.Config(
            bridge(args.role, client), host="127.0.0.1", port=port, access_log=False
        )
        await uvicorn.Server(cfg).serve()


if __name__ == "__main__":
    asyncio.run(main())
