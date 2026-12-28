"""Retry only Harbor's separate verifier, pointing it to the exact original artifacts.
Nothing here invokes an agent, rewrites a trial or replaces a valid grade."""

from audit import *
from datetime import datetime, timezone
import asyncio, re


def identity(p):
    a = p / "artifacts"
    return dict(
        id=load(p / "result.json")["id"],
        trial=p.name,
        slug=Path(load(p / "config.json")["task"]["path"]).name,
        artifacts=digest(a),
        trajectory=hashlib.sha256(
            (p / "agent/trajectory.json").read_bytes()
        ).hexdigest(),
    )


async def main(name, batch):
    from harbor.trial.trial import Trial
    from harbor.models.trial.config import TrialConfig

    assert re.fullmatch("[a-z0-9_-]+", batch) and re.fullmatch("[a-zA-Z0-9_-]+", name)
    runs = BASE / "regrades"
    (p,) = list((BASE / "jobs").glob("original-*/" + name))
    raw = load(p / "result.json")
    assert raw["exception_info"][
        "exception_type"
    ] == "RewardFileNotFoundError" and not raw.get("verifier_result")
    assert (p / "verifier/grading_error.json").exists() and not (
        p / "verifier/reward.json"
    ).exists()
    assert not list(runs.glob("*/" + name + "/accepted.json"))
    assert (p / "artifacts/logs/agent/trajectory.json").read_bytes() == (
        p / "agent/trajectory.json"
    ).read_bytes()
    assert load(p / "agent/trajectory.json")["extra"]["native_status"] in (
        "completed",
        "failed",
    )
    provenance = identity(p)
    assert (runs / batch / name).exists() == False
    cfg = TrialConfig.model_validate_json((p / "config.json").read_bytes())
    assert cfg.trial_name == name and Path(cfg.trials_dir) == p.parent
    assert (
        cfg.verifier.env["GRADING_MODEL"] == "openrouter/" + JMODEL
        and cfg.verifier.env["OPENROUTER_API_BASE"] == JAPI
    )
    cfg.trials_dir = runs / batch
    trial = await Trial.create(cfg)
    assert trial.paths.trial_dir == runs / batch / name
    assert trial._verifier_timeout_sec == 3600
    dest = trial.paths.trial_dir
    stamp = lambda: datetime.now(timezone.utc).isoformat()
    proof = dict(
        source=provenance,
        started_at=stamp(),
        model=JMODEL,
        temperature=0.1,
        provider="OpenRouter",
        agent_invoked=False,
    )
    (dest / "source.json").write_text(json.dumps(proof, indent=2) + "\n")
    print("verifier only", name, batch, "started", proof["started_at"], flush=True)
    result = await trial._run_separate_verifier(
        key="trial",
        timeout_sec=trial._verifier_timeout_sec,
        artifacts_dir=p / "artifacts",
        user=trial.task.config.verifier.user,
    )
    assert identity(p) == provenance
    assert not (dest / "verifier/grading_error.json").exists()
    scores = score_criteria(
        provenance["slug"], load(dest / "verifier/grade_details.json"), result.rewards
    )
    assert load(dest / "verifier/reward.json") == result.rewards
    proof.update(finished_at=stamp(), rewards=result.rewards)
    t = dest / "accepted.tmp"
    t.write_text(json.dumps(proof, indent=2) + "\n")
    t.replace(dest / "accepted.json")
    print("valid", name, "criteria", len(scores["criteria"]), flush=True)


if __name__ == "__main__":
    asyncio.run(main(*sys.argv[1:]))
