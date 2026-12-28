"""Plan, run or score the frozen programming cohorts. No inference in plan mode."""

import argparse, hashlib, json, os, secrets, subprocess, sys, tomllib, shutil
from pathlib import Path
from urllib.parse import urlsplit
from pier import job_config

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def read(f):
    return json.loads(f.read_bytes())


def save(f, obj):
    f.parent.mkdir(parents=True, exist_ok=True)
    with f.open("x") as stream:
        json.dump(obj, stream, indent=2)
        stream.write("\n")


CONFIG = read(HERE / "config.json")
SHORT = {"tb21": "tb", "swev": "swe", "deepswe": "deep"}


def digest(folder):
    h = hashlib.sha256()
    for f in sorted(folder.rglob("*")):
        if f.is_file() and not set(f.parts) & {"__pycache__", ".DS_Store"}:
            h.update(
                str(f.relative_to(folder)).encode()
                + b"\0"
                + hashlib.sha256(f.read_bytes()).digest()
            )
    return h.hexdigest()


def select(bench, tasks):
    rows = read(ROOT / "evidence/coding.json")[bench]
    ids = {
        hashlib.sha256(f.parent.name.encode()).hexdigest(): f.parent.name
        for f in tasks.glob("*/task.toml")
    }
    names = [ids[r["tarefa_sha256"]] for r in rows]
    if len(set(names)) != read(ROOT / "protocols.json")["benchmarks"][bench]["n"]:
        raise ValueError("Incomplete or duplicate tasks")
    if bench == "deepswe":
        rev = subprocess.check_output(
            ["git", "-C", str(tasks), "rev-parse", "HEAD"], text=True
        ).strip()
        if rev != CONFIG[bench]["revisao"] or subprocess.check_output(
            ["git", "-C", str(tasks), "status", "--porcelain", "--", "."]
        ):
            raise ValueError("Unexpected DeepSWE revision or changes")
    else:
        for name, row in zip(names, rows):
            if digest(tasks / name) != row["source_sha256"]:
                raise ValueError("Dataset mismatch " + name)
    return names


def config(b, tasks, p, name, url):
    h = CONFIG["harbor"]
    if b == "deepswe":
        a = job_config(
            tasks,
            p,
            [name],
            "s51",
            "xhigh",
            url,
            1,
            CONFIG[b]["request_timeout_sec"],
            {},
        )
        a["agents"][0]["env"]["OPENAI_API_KEY"] = "unused-local-proxy"
        return a
    cfg = {
        k: h[k]
        for k in (
            "agent_timeout_multiplier",
            "agent_setup_timeout_multiplier",
            "environment_build_timeout_multiplier",
            "n_attempts",
            "n_concurrent_trials",
            "retry",
        )
    }
    provider = dict(
        npm=h["provider_npm"],
        name="s51 xhigh",
        options=dict(baseURL=url, apiKey="dummy", timeout=False),
        models={"s51": dict(name="s51", limit=h["limit"])},
    )
    oc = dict(
        provider={"maritaca": provider},
        agent=CONFIG[b]["agent"],
        compaction=h["compaction"],
    )
    if b == "tb21":
        oc["snapshot"] = False
    agent = dict(
        name=h["agent"],
        model_name="maritaca/s51",
        extra_allowed_hosts=[urlsplit(url).hostname],
        kwargs=dict(version=h["agent_version"], opencode_config=oc),
    )
    return dict(
        cfg,
        job_name="native",
        jobs_dir=str(p / "jobs"),
        datasets=[dict(path=str(tasks), task_names=[name])],
        agents=[agent],
    )


def restrict_swe(tasks, dest, names):
    # The original no-network variant differs only by the agent network policy.
    for name in names:
        target = dest / name
        if not target.exists():
            shutil.copytree(tasks / name, target)
            f = target / "task.toml"
            text = f.read_text()
            if "network_mode" not in tomllib.loads(text)["agent"]:
                text = text.replace(
                    "[agent]\n", '[agent]\nnetwork_mode = "allowlist"\n', 1
                )
                f.write_text(text)
        agent = tomllib.loads((target / "task.toml").read_text())["agent"]
        if agent.get("network_mode") != "allowlist" or agent.get("allowed_hosts"):
            raise ValueError("Unexpected network policy")
    return dest


def classify(b, p, name, log):
    files = list((p / "jobs/native").glob("*/result.json"))
    assert len(files) <= 1
    data = read(files[0]) if files else {}
    if data:
        assert data["task_name"].split("/")[-1] == name
    reward = ((data.get("verifier_result") or {}).get("rewards") or {}).get("reward")
    assert reward is None or reward in (0, 1)
    error = (data.get("exception_info") or {}).get("exception_type")
    receipts = (
        [json.loads(line) for line in log.read_text().splitlines()]
        if log.exists()
        else []
    )
    calls = dict(
        count=len(receipts),
        input=sum(x.get("input", 0) for x in receipts),
        output=sum(x.get("output", 0) for x in receipts),
    )
    last = (
        [receipts[-1]["status"], receipts[-1].get("finish")]
        if receipts
        else [None, None]
    )
    infra = bool(reward is None or not calls.get("count") or last[0] != 200)
    outcome = "needs_review" if infra else "scored"
    epipe = 0
    last_event = None
    verified = False
    api_bad = False
    if b != "deep" and files:
        d = files[0].parent
        logs = d / "agent/opencode.txt"
        verified = (d / "agent/network-check.txt").is_file()
        if logs.exists():
            with logs.open(errors="replace") as f:
                for line in f:
                    if line.startswith("error: EPIPE: broken pipe"):
                        epipe += 1
                    if line.startswith('{"type"'):
                        try:
                            e = json.loads(line)
                        except ValueError:
                            continue
                        last_event = e["type"]
                        if e["type"] == "error":
                            api_bad = True
        if not verified or api_bad or last_event != "step_finish":
            outcome = "needs_review"
        if b == "tb":
            vf = d / "verifier/test-stdout.txt"
            if (
                name == "adaptive-rejection-sampler"
                and vf.exists()
                and "No such file or directory: 'Rscript'"
                in vf.read_text(errors="replace")
            ):
                outcome = "needs_review"
        if error and not (
            epipe
            and last_event == "step_finish"
            and error in ("NonZeroAgentExitCodeError", "NetworkConnectionError")
        ):
            outcome = "needs_review"
    elif error:
        outcome = "needs_review"
    if (
        last[0] == 200
        and last[1] in ("length", "empty", "content_filter")
        and (b == "deep" or verified)
    ):
        outcome = "invalid_output"
    return dict(task=name, reward=reward, exception=error, api=calls, outcome=outcome)


def main():
    os.umask(0o077)
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("bench", choices=SHORT)
    ap.add_argument("phase", choices=["plan", "execute", "score"])
    ap.add_argument("--tasks", required=True, type=Path)
    ap.add_argument("--bridge", default="http://172.17.0.1:19854")
    ap.add_argument("--output", type=Path, default=ROOT / "runs/coding")
    ap.add_argument(
        "--pier", type=Path, help="Pier Python in the environment created by setup.sh"
    )
    ap.add_argument(
        "--replay",
        type=Path,
        help="Unmodified SWE submission directory with sha256.json and files/",
    )
    ap.add_argument("--limit", type=int)
    args = ap.parse_args()
    b = args.bench
    host = urlsplit(args.bridge)
    if (
        host.scheme not in ("http", "https")
        or not host.hostname
        or host.username
        or host.password
        or host.query
        or host.fragment
        or host.path
    ):
        ap.error("An isolated bridge origin without credentials is required")
    tasks = args.tasks.resolve()
    names = select(b, tasks)
    out = args.output.resolve() / b
    if args.replay:
        if b != "swev" or args.phase != "execute" or args.replay.name not in names:
            ap.error("Replay requires an existing SWE task directory")
        name = args.replay.name
        dest = out / "replays" / name
        url = args.bridge + "/" + secrets.token_hex(16) + "/v1"
        cfg = config(
            b, restrict_swe(tasks, out / "restricted", [name]), dest, name, url
        )
        if name == "psf__requests-2317":
            cfg["verifier"] = {
                "env": {
                    "REQUESTS_CA_BUNDLE": "/tmp/httpbin-roots.pem",
                    "HTTPBIN_URL": "http://localhost:18735/",
                }
            }
        save(dest / "job.json", cfg)
        env = {
            k: os.environ[k]
            for k in ("PATH", "HOME", "USER", "VIRTUAL_ENV", "LANG", "TMPDIR")
            if k in os.environ
        }
        env.update(
            BENCHMARK="swe",
            CASE_NAME=name,
            PILOT_MODEL="s51",
            PILOT_URL=url,
            BRIDGE_HOST=host.hostname,
            SUBMISSION=str(args.replay.resolve()),
            HARBOR_DISABLE_TELEMETRY="1",
        )
        subprocess.run(
            [
                sys.executable,
                str(HERE / "replay.py"),
                "run",
                "-c",
                str(dest / "job.json"),
                "-y",
            ],
            cwd=dest,
            env=env,
            check=True,
        )
        print("Inspect the native verifier output in", dest)
        return
    if args.limit is not None:
        if args.phase == "score" or args.limit < 1:
            ap.error("Score requires the complete cohort")
        names = names[: args.limit]
    if args.phase == "plan":
        print(len(names), "tasks")
        print(
            json.dumps(
                config(b, tasks, out / names[0], names[0], args.bridge + "/TRIAL/v1"),
                indent=2,
            )
        )
        return
    if args.phase == "execute" and b == "swev":
        tasks = restrict_swe(tasks, out / "restricted", names)
    rows = []
    for name in names:
        folder = out / name
        decision = folder / "decision.json"
        if not decision.exists() and args.phase == "execute":
            if folder.exists():
                raise RuntimeError(f"Inspect previous incomplete attempt in {folder}")
            for attempt in range(1, 4):
                token = secrets.token_hex(16)
                p = folder / str(attempt)
                url = f"{args.bridge}/{token}/v1"
                save(p / "job.json", config(b, tasks, p, name, url))
                env = {
                    k: os.environ[k]
                    for k in ("PATH", "HOME", "USER", "VIRTUAL_ENV", "LANG", "TMPDIR")
                    if k in os.environ
                }
                env.update(
                    BENCHMARK=SHORT[b],
                    CASE_NAME=name,
                    PILOT_MODEL="s51",
                    PILOT_URL=url,
                    BRIDGE_HOST=host.hostname,
                    LITELLM_LOCAL_MODEL_COST_MAP="true",
                    HARBOR_DISABLE_TELEMETRY="1",
                    DEEPSWE_SUBNET_STATE=str(out / "network-subnets.json"),
                )
                if b == "deepswe":
                    if not args.pier:
                        ap.error("--pier required")
                    cmd = [str(args.pier.resolve()), "-m", "pier.cli.main"]
                else:
                    cmd = [sys.executable, str(HERE / "guard.py")]
                rc = subprocess.call(
                    cmd + ["run", "-c", str(p / "job.json"), "-y"], cwd=p, env=env
                )
                log = Path(os.environ.get("S51_RECEIPTS", ROOT / "runs/receipts")) / (
                    token + ".jsonl"
                )
                row = classify(SHORT[b], p, name, log)
                save(p / "exit.json", dict(row, returncode=rc))
                if row["outcome"] == "needs_review":
                    raise RuntimeError(f"Missing valid result, inspect {p}")
                if row["outcome"] == "invalid_output":
                    if attempt < 3:
                        continue
                    row.update(policy_zero=True, native_reward=row["reward"], reward=0)
                save(decision, dict(row, attempts=attempt))
                break
        row = read(decision)
        if row["task"] != name or row["reward"] not in (0, 1):
            raise ValueError(name)
        rows.append(row)
    print(
        b,
        len(rows),
        "tasks",
        100 * sum(r["reward"] for r in rows) / len(rows),
        "points",
    )


if __name__ == "__main__":
    main()
