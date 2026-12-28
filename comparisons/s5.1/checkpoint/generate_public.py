from prepare_public import *
import generate_exams as core
from typing import List, Dict, Any, Optional

B = "marca_public"
conf = read(T / "protocol.json")
jobs = read(T / "jobs.json")
assert sign(jobs) == conf["jobs_hash"] and len(jobs) == 104
assert (
    conf["sampling"] == dict(p["sampling"], temperature=1.0)
    and p["template"] == conf["template"]
)
core.P["temperature"][B] = 1.0
sys_prompt = next(
    ast.literal_eval(n.value)
    for n in ast.parse((C / "main.py").read_text()).body
    if isinstance(n, ast.Assign)
    and getattr(n.targets[0], "id", None) == "system_prompt"
)


def get_tools(key):
    env = dict(
        transport(key),
        ABC=abc.ABC,
        abstractmethod=abc.abstractmethod,
        List=List,
        Dict=Dict,
        Any=Any,
        Optional=Optional,
    )
    native_defs(C / "tool/tools.py", ["BaseTool", "SearchTool", "PageScraperTool"], env)
    items = [env[t]() for t in ("SearchTool", "PageScraperTool")]
    schemas = [t.get_openai_compatible_schema() for t in items]
    assert [a["function"]["name"] for a in schemas] == ["search", "page_scraper"]
    return {t.name: t for t in items}, schemas


def scrape_failure(t, ex):
    # Preserve the pinned scraper's own output for a persistent page-level failure.
    if t.name != "page_scraper" or not isinstance(ex, httpx.HTTPStatusError):
        return None
    r = ex.response
    if r.status_code != 500 or str(r.request.url) != "https://scrape.serper.dev":
        return None
    try:
        body = r.json()
    except ValueError:
        return None
    if (
        not isinstance(body, dict)
        or body.get("statusCode") != 500
        or "markdown" in body
    ):
        return None
    if not re.fullmatch(
        r"scraping failed[.!]?", str(body.get("message", "")).strip(), re.I
    ):
        return None
    return t.format_results(body)


def invoke(k, path, call):
    fn = call["function"]
    t = tools[fn["name"]]
    params = json.loads(fn["arguments"])
    assert list(params) == ["query" if t.name == "search" else "url"] and all(
        isinstance(x, str) for x in params.values()
    )
    if path.exists():
        z = read(path)
        assert z["call"] == sign(call)
        return z["output"]
    delays = (5, 10, 20, 60, 180, 300) if t.name == "page_scraper" else (5, 10, 20)
    for i in range(len(delays) + 1):
        try:
            out = t.execute(**params)
            assert isinstance(out, str)
            break
        except (httpx.HTTPError, json.JSONDecodeError) as ex:
            if isinstance(ex, httpx.HTTPStatusError) and ex.response.status_code in (
                401,
                402,
                403,
            ):
                raise
            if i >= 3:
                out = scrape_failure(t, ex)
                if out is not None:
                    break
            if i == len(delays):
                raise
            time.sleep(delays[i])
    freeze(path, dict(call=sign(call), output=out))
    return out


def one(k):
    with (T / (sign(k) + ".lock")).open("a") as guard:
        fcntl.flock(guard, fcntl.LOCK_EX)
        return resume_case(k)


def resume_case(k):
    a = dest("answers", B, k)
    q = jobs[k]
    if a.is_file():
        return
    root = L / "receipts" / B / k
    for attempt in range(3):
        msgs = [
            dict(role="system", content=sys_prompt),
            dict(role="user", content=q["question"]),
        ]
        err = root / str(attempt) / "invalid.json"
        if err.exists():
            continue
        for i in range(40):
            turn = f"{attempt}/{i}"
            row = core.generate(B, k, turn, msgs, schemas)
            msg = row["message"]
            calls = msg.get("tool_calls") or []
            if not calls:
                freeze(
                    a,
                    dict(
                        id=k,
                        source_id=q["id"],
                        lang=q["lang"],
                        category=q["category"],
                        response=msg["content"],
                        attempt=attempt,
                        turns=i + 1,
                        effort="xhigh",
                        profile_hash=sign(conf),
                        question_hash=sign(q),
                        generation_error=False,
                    ),
                )
                return
            msgs.append(msg)
            try:
                for j, call in enumerate(calls):
                    output = invoke(k, root / turn / f"tool-{j}.json", call)
                    msgs.append(
                        dict(
                            role="tool",
                            tool_call_id=call["id"],
                            name=call["function"]["name"],
                            content=output,
                        )
                    )
            except (AssertionError, KeyError, json.JSONDecodeError, TypeError) as ex:
                freeze(
                    err, dict(reason="invalid_tool_call", turns=i + 1, **failure(ex))
                )
                break
        else:
            freeze(err, dict(reason="max_iterations", turns=40))
    assert all((root / str(j) / "invalid.json").is_file() for j in range(3))
    freeze(
        a,
        dict(
            id=k,
            source_id=q["id"],
            lang=q["lang"],
            category=q["category"],
            response="Error",
            attempt=2,
            turns=0,
            effort="xhigh",
            profile_hash=sign(conf),
            question_hash=sign(q),
            generation_error=True,
        ),
    )


def start():
    global tools, schemas
    tools, schemas = get_tools(os.environ["SERPER_API_KEY"])
