"""Create an immutable manifest for the APEX-Agents 1.1 public leaderboard."""

import json, tomllib, hashlib, shutil, collections
from pathlib import Path
import os

HERE = Path(__file__).resolve().parent
BASE = Path(os.environ.get("APEX_ROOT", HERE.parent / ".cache/apex")).resolve()
DATA = BASE / "data/apex-agents-1-1"
DSET = "mercor/apex-agents-1-1@1.1.3"
DREV = "sha256:540370a1e143b944c8c47ce196898be89cfaa1d6c473f8e6a9a7f88a0b29a319"
AREV = "657bf9f4232c116f343d5b547e2a2e37f276bb78"
MODEL = "S5.1"
AIP = "192.0.2.53"
JIP = "192.0.2.52"
API = f"http://{AIP}:19853/v1"
JAPI = f"http://{JIP}:19852/v1"
JMODEL = "deepseek/deepseek-v4.1-flash"
FIRST = "128-jr-1-f7f95d92"
EXTRA = dict(reasoning_effort="xhigh", max_tokens=65536)


def load(path):
    return json.loads(path.read_bytes())


def digest(folder):
    h = hashlib.sha256()
    for p in sorted(folder.rglob("*")):
        assert not p.is_symlink()
        if p.is_file() and "__pycache__" not in p.parts and ".venv" not in p.parts:
            h.update(
                str(p.relative_to(folder)).encode()
                + b"\0"
                + hashlib.sha256(p.read_bytes()).digest()
            )
    return h.hexdigest()


def restrict(text):
    before = tomllib.loads(text)
    for section, ip in [("agent", AIP), ("verifier", JIP)]:
        marker = f"[{section}]\n"
        assert text.count(marker) == 1
        text = text.replace(
            marker, marker + f'network_mode = "allowlist"\nallowed_hosts = ["{ip}"]\n'
        )
        before[section].update(network_mode="allowlist", allowed_hosts=[ip])
    assert tomllib.loads(text) == before
    return text


def manifest():
    pins = {
        name: row["pin"] for name, row in load(HERE / "config.json")["tasks"].items()
    }
    rows = {}
    for f in sorted(DATA.glob("*/task.toml")):
        slug = f.parent.name
        cfg = tomllib.loads(f.read_text())
        native = load(f.parent / "tests/grading_config.json")
        meta = cfg["metadata"]
        world = meta["world_slug"]
        assert (
            cfg["task"]["name"] == "mercor/" + slug
            and meta["task_slug"][-9:] == slug[-9:]
            and slug in pins
        )
        assert (
            meta["agent_config_id"] == "loop_truncated_tools_agent"
            and cfg["agent"]["timeout_sec"] == 11700
        )
        assert cfg["verifier"]["environment_mode"] == "separate"
        assert (
            cfg["environment"]["mcp_servers"][0]["url"] == "http://localhost:8000/mcp"
        )
        assert (
            meta["task_id"] == native["metadata"]["task_id"]
            and meta["world_id"] == native["metadata"]["world_id"]
        )
        assert (
            native["grading_settings"]["llm_judge_model"]
            == "fireworks_ai/accounts/fireworks/models/deepseek-v4p1-flash"
        )
        assert native["grading_settings"]["llm_judge_extra_args"] == dict(
            temperature=0.1
        )
        criteria = [v["verifier_id"] for v in native["verifiers"]]
        assert len(set(criteria)) == len(criteria) > 0
        domain = next(
            x
            for x in ["law", "management-consulting", "investment-banking"]
            if world.startswith(x)
        )
        rows[slug] = dict(
            task=meta["task_id"],
            domain=domain,
            world=meta["world_id"],
            pin=pins[slug],
            criteria=criteria,
            scorer=native["scoring_config"]["scoring_defn_id"],
            digest=digest(f.parent),
        )
        restrict(f.read_text())
    assert len(rows) == len(set(x["task"] for x in rows.values())) == 240
    assert len(set(x["world"] for x in rows.values())) == 31
    assert set(collections.Counter(x["domain"] for x in rows.values()).values()) == {80}
    assert sum(len(x["criteria"]) for x in rows.values()) == 954
    agent = BASE / "agent/apex_loop_truncated_tools_agent"
    a = load(agent / "manifest.json")["agent"]["agent_config_values"]
    assert (
        a["max_steps"] == 100
        and a["timeout"] == 10800
        and a["max_output_chars"] == 32768
        and a["max_output_lines"] == 200
    )
    return dict(
        dataset=DSET,
        pin=DREV,
        agent_commit=AREV,
        agent_files=digest(agent),
        agent_settings=a,
        model=MODEL,
        model_settings=EXTRA,
        repetitions=1,
        judge=JMODEL,
        judge_provider="OpenRouter",
        judge_temperature=0.1,
        tasks=rows,
    )


def stage():
    m = manifest()
    assert load(HERE / "config.json") == m
    dest = BASE / "staged"
    for name in m["tasks"]:
        src = DATA / name
        target = dest / ("first" if name == FIRST else "rest") / name
        if target.exists():
            raise FileExistsError(target)
        shutil.copytree(src, target)
        (target / "task.toml").write_text(restrict((src / "task.toml").read_text()))
    assert len(list(dest.glob("*/*/task.toml"))) == 240


if __name__ == "__main__":
    import sys

    if sys.argv[1:] == ["--stage"]:
        stage()
    else:
        assert manifest() == load(HERE / "config.json")
    print("240 unique tasks, 31 worlds, 954 criteria, one attempt each")
