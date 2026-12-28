"""Audit one independent original APEX run. Keep incomplete or invalid trials out of the result."""

from prepare import *
from statistics import fmean
import random, sys, math

DB = load(HERE / "config.json")
TASKS = DB["tasks"]


def require(ok, note):
    if not ok:
        raise ValueError(note)


def score_criteria(slug, details, rewards):
    require(details["grading_run_status"] == "completed", "Grade not completed")
    items = details["verifier_results"]
    expected = TASKS[slug]["criteria"]
    require(
        len(items) == len(expected)
        and set(v["verifier_id"] for v in items) == set(expected),
        "Unexpected or missing criteria",
    )
    numbers = {}
    for v in items:
        k = v["verifier_id"]
        require(
            str(v["status"]).lower() in ("ok", "completed", "success", "passed")
            and v["score"] in (0, 1),
            "Invalid criterion",
        )
        require(rewards[k] == v["score"], "Criterion reward mismatch")
        numbers[k] = int(v["score"])
    native = float(rewards["reward"])
    require(
        0 <= native <= 1
        and math.isclose(
            native, float(details["scoring_results"]["final_score"]), abs_tol=1e-7
        ),
        "Invalid native reward",
    )
    return dict(
        passed=int(all(numbers.values())),
        mean_score=fmean(numbers.values()),
        native_reward=native,
        criteria=numbers,
    )


def trial(p):
    r = load(p / "result.json")
    slug = r["task_name"].split("/")[-1]
    require(
        slug in TASKS
        and r["trial_name"] == p.name
        and r.get("id")
        and r.get("finished_at"),
        "Invalid identity or unfinished",
    )
    recovery = None
    if r.get("exception_info"):
        accepted = list((BASE / "regrades").glob("*/" + p.name + "/accepted.json"))
        require(
            len(accepted) == 1
            and r["exception_info"]["exception_type"] == "RewardFileNotFoundError"
            and not r.get("verifier_result"),
            "Harbor exception",
        )
        require(
            (p / "verifier/grading_error.json").exists()
            and not (p / "verifier/reward.json").exists(),
            "Unexpected original grade",
        )
        recovery = load(accepted[0])
        require(
            recovery["model"] == JMODEL
            and recovery["provider"] == "OpenRouter"
            and recovery["temperature"] == 0.1
            and recovery["agent_invoked"] is False,
            "Unexpected verifier configuration",
        )
        require(
            recovery["source"]
            == dict(
                id=r["id"],
                trial=p.name,
                slug=slug,
                artifacts=digest(p / "artifacts"),
                trajectory=hashlib.sha256(
                    (p / "agent/trajectory.json").read_bytes()
                ).hexdigest(),
            ),
            "Unmatched regrade artifacts",
        )
    else:
        require(r.get("reward_valid", True), "Harbor reward invalid")
    require(
        not any(s.get("exception_info") for s in r.get("step_results") or []),
        "Harbor step exception",
    )
    require(r["config"]["agent"]["model_name"] == "openai/" + MODEL, "Wrong model")
    a = p / "agent"
    v = (accepted[0].parent if recovery else p) / "verifier"
    require(
        load(a / "isolation-check.json")
        == dict(model=MODEL, settings=EXTRA, allowed=[AIP], judge_access=False),
        "Unverified isolation",
    )
    cfg = load(a / "agent_config.json")
    require(
        cfg["agent_config_id"] == "loop_truncated_tools_agent"
        and cfg["agent_config_values"] == DB["agent_settings"],
        "Agent settings mismatch",
    )
    traj = load(a / "trajectory.json")
    status = traj["extra"]["native_status"]
    require(status in ("completed", "failed") and traj["steps"], "Incomplete run")
    n = sum(s["source"] == "agent" for s in traj["steps"])
    require(
        n > 0 and not (v / "grading_error.json").exists(),
        "No inference or grading error",
    )
    rewards = recovery["rewards"] if recovery else r["verifier_result"]["rewards"]
    require(load(v / "reward.json") == rewards, "Mismatched on-disk rewards")
    results = score_criteria(slug, load(v / "grade_details.json"), rewards)
    if recovery:
        results["verifier_retry"] = dict(
            batch=accepted[0].parents[1].name,
            reason="Original verifier did not produce reward",
            same_artifacts=True,
            agent_repeated=False,
        )
    return dict(
        slug=slug,
        id=r["id"],
        trial=p.name,
        domain=TASKS[slug]["domain"],
        status=status,
        steps=n,
        seconds=traj["extra"]["time_elapsed_sec"],
        **results,
    )


def summarize(rows):
    return {
        **{
            k: fmean(r[k] for r in rows)
            for k in ["passed", "mean_score", "native_reward"]
        },
        "n": len(rows),
        "n_pass": sum(r["passed"] for r in rows),
    }


def inspect():
    rows = []
    issues = []
    active = collections.Counter()
    allocation = BASE / "slots/plan.json"
    plan = load(allocation) if allocation.exists() else None
    if plan:
        require(
            collections.Counter(sum(plan.values(), []))
            == collections.Counter(TASKS.keys()),
            "Partition mismatch",
        )
    held = []
    dispatched = set()
    by_job = collections.Counter()
    done = collections.Counter()
    for f in sorted((BASE / "jobs").glob("original-*/*/config.json")):
        p = f.parent
        group = p.parent.name.removeprefix("original-")
        if plan:
            name = Path(load(f)["task"]["path"]).name
            if group == "rest" and name in plan["extra"]:
                # Reassigned reservations are never attempts. Retain every directory and
                # fail if any reached agent setup or grading. No grade is discarded.
                files = [
                    d
                    for folder in ("agent", "verifier")
                    for d in (p / folder).rglob("*")
                    if d.is_file() and d.stat().st_size
                ]
                if files:
                    issues.append(
                        dict(
                            attempt=p.name,
                            reason="Reassigned task unexpectedly started on old queue",
                        )
                    )
                    continue
                if (p / "result.json").is_file():
                    rec = load(p / "result.json")
                    if (
                        rec.get("verifier_result")
                        or rec.get("agent_execution")
                        or rec.get("agent_setup")
                    ):
                        issues.append(
                            dict(
                                attempt=p.name,
                                reason="Unexpected execution on old queue",
                            )
                        )
                        continue
                held.append(name)
                continue
            require(
                group in plan and name in plan[group] and name not in dispatched,
                "Unexpected or duplicate assignment",
            )
            dispatched.add(name)
            by_job[group] += 1
        if not (p / "result.json").is_file():
            if (p / "agent/trajectory.json").exists():
                active["grading"] += 1
            elif (p / "agent/isolation-check.json").exists():
                active["inference"] += 1
            else:
                active["setup"] += 1
            continue
        try:
            row = trial(p)
            if plan:
                require(row["slug"] == name, "Wrong task identity")
            rows.append(row)
            done[group] += 1
        except Exception as e:
            issues.append(
                dict(
                    attempt=p.name,
                    reason=str(e)[:140] if type(e) == ValueError else type(e).__name__,
                )
            )
    require(
        len(set(x["slug"] for x in rows)) == len({x["id"] for x in rows}) == len(rows),
        "Duplicate valid attempt",
    )
    out = dict(
        complete=not issues and not active and len(rows) == len(TASKS),
        valid=len(rows),
        plan=240,
        active=dict(active),
        errors=issues,
        rows=rows,
        score=summarize(rows) if rows else None,
    )
    out["verifier_only_retries"] = sum("verifier_retry" in r for r in rows)
    if plan:
        out["dispatch"] = {
            "slots": {"rest": 8, "extra": 2},
            "total_by_batch": {g: len(v) for g, v in plan.items()},
            "started": dict(by_job),
            "valid": dict(done),
            "reassigned_reservations_without_inference": len(held),
        }
    if out["complete"]:
        out["by_domain"] = {
            d: summarize([r for r in rows if r["domain"] == d])
            for d in sorted({r["domain"] for r in rows})
        }
        rng = random.Random(20261227)
        rates = sorted(
            fmean(rng.choices([x["passed"] for x in rows], k=len(rows)))
            for _ in range(10000)
        )
        out["pass_at_1_task_bootstrap_95"] = [rates[249], rates[9749]]
        out["method"] = {k: v for k, v in DB.items() if k != "tasks"}
    return out


if __name__ == "__main__":
    r = inspect()
    if "--full" not in sys.argv:
        r.pop("rows")
    print(json.dumps(r))
