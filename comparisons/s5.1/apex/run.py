"""Separate the first task as a check, never include it twice."""

from prepare import *
import json, subprocess, sys, os


def command(which, workers):
    if which not in ("first", "rest") or not (1 <= workers <= 12):
        raise ValueError("Invalid group or concurrency")
    root = BASE / "staged" / which
    cmd = [
        "harbor",
        "run",
        "--path",
        str(root),
        "--job-name",
        "original-" + which,
        "--jobs-dir",
        str(BASE / "jobs"),
        "--n-attempts",
        "1",
        "--max-retries",
        "0",
        "--n-concurrent",
        str(1 if which == "first" else workers),
        "--agent",
        "guard:Guarded",
        "--model",
        "openai/" + MODEL,
        "--ak",
        "gateway_url=http://localhost:8000/mcp",
        "--agent-setup-timeout-multiplier",
        "4",
        "--allow-agent-host",
        AIP,
        "--yes",
    ]
    agentvars = {
        "OPENAI_API_KEY": "local-bridge",
        "OPENAI_BASE_URL": API,
        "OPENAI_API_BASE": API,
        "APEX_MODEL_EXTRA_ARGS": json.dumps(EXTRA, separators=(",", ":")),
    }
    judgevars = {
        "OPENROUTER_API_KEY": "local-bridge",
        "OPENROUTER_API_BASE": JAPI,
        "GRADING_MODEL": "openrouter/" + JMODEL,
    }
    for flag, values in [("--ae", agentvars), ("--ve", judgevars)]:
        for k, v in values.items():
            cmd.extend([flag, f"{k}={v}"])
    return cmd


def main():
    from audit import inspect

    which = sys.argv[1]
    if which == "rest":
        r = inspect()
        assert not r["errors"] and len(r["rows"]) == 1 and r["rows"][0]["slug"] == FIRST
    if (BASE / "jobs" / ("original-" + which)).exists():
        raise RuntimeError("Job already exists")
    env = {
        k: os.environ[k]
        for k in ("HOME", "PATH", "LANG", "VIRTUAL_ENV", "USER", "TMPDIR")
        if k in os.environ
    }
    env.update(
        PYTHONPATH=os.pathsep.join(
            [str(HERE), str(BASE / "agent/apex_loop_truncated_tools_agent")]
        ),
        PYTHONDONTWRITEBYTECODE="1",
        OPENAI_API_KEY="local-bridge",
        OPENAI_BASE_URL=API,
        OPENAI_API_BASE=API,
        DOCKER_BUILDKIT="1",
        HARBOR_DISABLE_TELEMETRY="1",
    )
    subprocess.run(command(which, int(sys.argv[2])), cwd=BASE, check=True, env=env)


if __name__ == "__main__":
    main()
