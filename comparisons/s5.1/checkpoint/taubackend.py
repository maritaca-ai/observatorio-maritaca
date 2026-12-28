from shared import *
import httpx, threading, concurrent.futures, math
from functools import lru_cache
import numpy as np
from litellm import ModelResponse
from tau2.utils import llm_utils
from tau2.knowledge.embedders.openai_embedder import OpenAIEmbedder
from tau2.knowledge.sandbox_manager import SandboxManager

lockio = threading.Lock()
client = httpx.Client(timeout=httpx.Timeout(400, connect=25), trust_env=False)
user = "gpt-4.1-2025-04-14"
embed = "text-embedding-3-large"
thread = threading.local()


def log(entry):
    with lockio:
        with (L / "tau-usage.jsonl").open("a") as f:
            f.write(
                json.dumps(
                    dict(time=now(), case=getattr(thread, "task", "check"), **entry)
                )
                + "\n"
            )


@lru_cache(maxsize=1)
def credential():
    return os.environ["OPENROUTER_API_KEY"]


def request(kind, q):
    model = q["model"]
    agent = kind == "candidate"
    if agent:
        assert model == p["model"] and q["reasoning_effort"] == "xhigh"
        endpoint = os.environ["S51_BASE_URL"].rstrip("/") + "/chat/completions"
        headers = (
            {"Authorization": "Bearer " + os.environ["S51_CHECKPOINT_KEY"]}
            if os.environ.get("S51_CHECKPOINT_KEY")
            else {}
        )
        q.update(chat_template_kwargs=p["template"], **p["sampling"])
    else:
        assert (kind, model) in [
            ("simulator", "openai/gpt-4.1"),
            ("embedding", "openai/" + embed),
        ]
        q.update(provider={"only": ["OpenAI"], "allow_fallbacks": False})
        endpoint = "https://openrouter.ai/api/v1/" + (
            "embeddings" if kind == "embedding" else "chat/completions"
        )
        headers = {"Authorization": "Bearer " + credential()}
    digest = sha(json.dumps(q, ensure_ascii=False, sort_keys=True).encode())
    for attempt in range(3):
        try:
            r = client.post(
                endpoint, json=q, headers=headers, timeout=5600 if agent else 400
            )
            if r.status_code != 200:
                log(
                    dict(
                        kind=kind,
                        status=r.status_code,
                        hash=digest,
                        model=model,
                        attempt=attempt + 1,
                    )
                )
                if r.status_code not in (429, 408, 500, 502, 503, 504, 529):
                    break
            else:
                resp = r.json()
                if kind == "embedding":
                    assert (
                        len(resp["data"]) == len(q["input"])
                        and len(resp["data"][0]["embedding"]) == 3072
                    )
                else:
                    assert (
                        resp["model"] in (model, "openai/gpt-4.1-2025-04-14")
                        and resp["choices"]
                    )
                    if not agent:
                        assert resp["provider"].lower() == "openai"
                log(
                    dict(
                        kind=kind,
                        model=model,
                        provider=resp.get("provider"),
                        usage=resp.get("usage"),
                        attempt=attempt + 1,
                        status=200,
                        hash=digest,
                    )
                )
                return resp
        except (httpx.HTTPError, json.JSONDecodeError) as ex:
            log(dict(kind=kind, attempt=attempt + 1, error=type(ex).__name__))
        if attempt < 2:
            time.sleep(7 * (attempt + 1))
    raise RuntimeError("transport " + kind)


def completion(*, model, messages, tools=None, tool_choice=None, **kw):
    q = dict(messages=messages)
    if tools:
        q.update(tools=tools, tool_choice=tool_choice or "auto")
    if model == p["model"]:
        assert kw.get("reasoning_effort") == "xhigh"
        q.update(model=p["model"], reasoning_effort="xhigh", max_tokens=65536)
        kind = "candidate"
    else:
        assert model == user, model
        q.update(model="openai/gpt-4.1", temperature=kw.get("temperature", 0))
        for k in (
            "response_format",
            "seed",
            "max_tokens",
            "max_completion_tokens",
            "stop",
            "parallel_tool_calls",
            "top_p",
        ):
            if kw.get(k) is not None:
                q[k] = kw[k]
        kind = "simulator"
    data = request(kind, q)
    return ModelResponse(**data)


def embed_init(self, model=embed, api_key=None):
    assert model == embed and not api_key
    self.model = model


def embeddings(self, texts):
    assert self.model == embed and texts
    out = []
    for i in range(0, len(texts), 32):
        req = dict(
            model="openai/" + embed, input=texts[i : i + 32], encoding_format="float"
        )
        data = request("embedding", req)
        batch = sorted(data["data"], key=lambda x: x["index"])
        assert [v["index"] for v in batch] == list(range(len(req["input"])))
        out.extend([v["embedding"] for v in batch])
    return np.array(out)


native_settings = SandboxManager._create_srt_settings


def sandbox_settings(self):
    assert not self.allow_writes
    native_settings(self)
    q = read(self.settings_path)
    assert not q["filesystem"]["allowWrite"] and not q["network"]["allowedDomains"]
    q["filesystem"]["denyRead"].extend(
        [
            "/Users",
            "/Volumes",
            "/Network",
            "/private/var/root",
            "/private/var/db",
            "/Library/Keychains",
        ]
    )
    save(self.settings_path, q)


def configure():
    llm_utils.completion = completion
    OpenAIEmbedder.__init__ = embed_init
    OpenAIEmbedder.embed = embeddings
    SandboxManager._create_srt_settings = sandbox_settings
