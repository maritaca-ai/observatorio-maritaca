"""Local paths and the BF16 checkpoint transport. Keep credentials out of results."""

import hashlib, json, os, sys, time, datetime, threading, fcntl, traceback
from pathlib import Path
import httpx

if not __debug__:
    raise RuntimeError("Source validation requires Python assertions")
os.umask(0o077)
ROOT = Path(__file__).resolve().parents[1]
H = ROOT / ".cache/observatory"
I = ROOT / ".cache/inputs"
L = ROOT / "runs/checkpoint"
L.mkdir(exist_ok=True, parents=True)
R = L
sys.path.insert(0, str(H / "src"))


def read(f):
    return json.loads(Path(f).read_bytes())


def save(f, d):
    f.parent.mkdir(parents=True, exist_ok=True)
    t = f.with_name(
        "." + f.name + "." + str(os.getpid()) + "-" + str(threading.get_ident())
    )
    t.write_text(json.dumps(d, allow_nan=False, ensure_ascii=False) + "\n")
    t.replace(f)


def freeze(f, d):
    if f.exists():
        if read(f) != d:
            raise ValueError(f"Conflicting result {f}")
    else:
        save(f, d)


def now():
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


def sha(b):
    return hashlib.sha256(b).hexdigest()


def record(f, d):
    with f.open("a") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        fh.write(json.dumps(dict(at=now(), **d)) + "\n")


def failure(exc):
    return dict(
        error=type(exc).__name__,
        frames=[
            [Path(t.filename).name, t.lineno]
            for t in traceback.extract_tb(exc.__traceback__)[-4:]
        ],
    )


conf = read(ROOT / "protocols.json")
checkpoint = conf["checkpoint"]
p = dict(
    model=os.environ.get("S51_MODEL", "S5.1"),
    template=checkpoint["chat_template_kwargs"],
    sampling=checkpoint["sampling"],
    max_tokens=65536,
)


def headers():
    key = os.environ.get("S51_CHECKPOINT_KEY")
    return {"Authorization": "Bearer " + key} if key else {}


def endpoint():
    return os.environ["S51_BASE_URL"].rstrip("/") + "/chat/completions"


def ask(body):
    for attempt in range(3):
        try:
            r = httpx.post(
                endpoint(), json=body, headers=headers(), timeout=5500, trust_env=False
            )
            r.raise_for_status()
            item = r.json()
            if item["model"] != p["model"] or item["usage"]["completion_tokens"] < 1:
                raise ValueError("Model or usage mismatch")
            return item
        except (httpx.HTTPError, ValueError):
            if attempt == 2:
                raise
            time.sleep(7 * (attempt + 1))
