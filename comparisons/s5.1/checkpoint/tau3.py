from shared import *
import subprocess, argparse

sierra = Path(os.environ.get("SIERRA_ROOT", ROOT / ".cache/sierra")).resolve()
os.environ["TAU2_DATA_DIR"] = str(sierra / "data")
srev = conf["benchmarks"]["tau3"]["revision"]
import random, threading, copy, concurrent.futures as cf, re, math, statistics

os.environ["LITELLM_LOCAL_MODEL_COST_MAP"] = "true"
os.environ["PYTHON_DOTENV_DISABLED"] = "1"
from taubackend import configure, thread, credential, user
from tau2.data_model.simulation import TextRunConfig, TerminationReason, SimulationRun
from tau2.runner.batch import get_tasks, run_single_task
from loguru import logger

logger.remove()
domains = dict(airline=50, retail=114, telecom=114, banking_knowledge=97)
b = "tau3"
out = L / b
out.mkdir(exist_ok=True)
trial_seed = random.Random(300).randint(0, 1000000)


def config(d):
    return TextRunConfig(
        domain=d,
        task_split_name="base",
        num_trials=1,
        max_steps=200,
        seed=300,
        llm_agent=p["model"],
        llm_args_agent={
            "reasoning_effort": "xhigh",
            "max_tokens": 65536,
            **p["sampling"],
        },
        llm_user=user,
        llm_args_user={"temperature": 0.0},
        auto_review=False,
        hallucination_retries=0,
        max_retries=0,
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("phase", choices=("prepare", "execute", "score"))
    phase = parser.parse_args().phase
    guard = (out / "run.lock").open("a")
    fcntl.flock(guard, fcntl.LOCK_EX | fcntl.LOCK_NB)
    configure()
    assert (
        subprocess.check_output(
            ["git", "-C", str(sierra), "rev-parse", "HEAD"], text=True
        ).strip()
        == srev
    )
    assert not subprocess.check_output(
        ["git", "-C", str(sierra), "status", "--porcelain", "--untracked-files=no"]
    )
    if phase == "execute":
        credential()
    jobs = {}
    manifest = dict(
        commit=srev,
        simulation_seed=trial_seed,
        domains={},
        simulator=user,
        model=p["model"],
        effort="xhigh",
        n_trials=1,
    )
    done = {}
    issues = []
    for d, n in domains.items():
        c = config(d)
        c.validate()
        assert (
            c.seed == 300
            and c.max_steps == 200
            and c.effective_user == "user_simulator"
        )
        if d == "banking_knowledge":
            assert c.retrieval_config == "alltools"
        tasks = get_tasks(task_set_name=d, task_split_name="base")
        assert len(set(t.id for t in tasks)) == len(tasks) == n
        (out / d).mkdir(exist_ok=True, parents=True)
        manifest["domains"][d] = dict(
            config=c.model_dump(mode="json"),
            tasks={t.id: sha(t.model_dump_json().encode()) for t in tasks},
        )
        jobs[d] = []
        for t in tasks:
            target = out / d / (sha(t.id.encode()) + ".json")
            if target.is_file():
                r = SimulationRun.model_validate_json(target.read_bytes())
                assert r.task_id == t.id and r.seed == trial_seed and r.trial == 0
                done[d, t.id] = r.reward_info.reward
            else:
                jobs[d].append((d, t, target))
    if phase == "prepare":
        print("Tau3", sum(domains.values()), "tasks", trial_seed)
        return
    freeze(L / "tau-plan.json", manifest)

    def one(d, t, target):
        thread.task = d + "/" + t.id
        assert not target.exists()
        r = run_single_task(config(d), t, seed=trial_seed, auto_review=False)
        r.seed = trial_seed
        r.trial = 0
        assert r.task_id == t.id
        if (
            r.termination_reason
            in [
                TerminationReason.INFRASTRUCTURE_ERROR,
                TerminationReason.UNEXPECTED_ERROR,
                TerminationReason.USER_ERROR,
            ]
            or r.reward_info is None
        ):
            review = L / "tau-review" / d
            review.mkdir(parents=True, exist_ok=True)
            save(
                review / (str(time.time_ns()) + "-" + target.name),
                r.model_dump(mode="json"),
            )
            raise RuntimeError("Review unscored trajectory")
        assert math.isfinite(r.reward_info.reward) and 0 <= r.reward_info.reward <= 1
        save(target, r.model_dump(mode="json"))
        return r.reward_info.reward

    def progress(active):
        stats = {}
        for d, n in domains.items():
            rewards = [v for (a, t), v in done.items() if a == d]
            stats[d] = dict(
                completed=len(rewards),
                total=n,
                score=statistics.mean(rewards) if rewards else None,
            )
        q = dict(
            updated=now(),
            domains=stats,
            total=len(done),
            active=active,
            issues=issues,
            complete=len(done) == 375,
        )
        if q["complete"]:
            q["macro"] = statistics.mean(v["score"] for v in stats.values())
        save(L / "tau3.json", q)

    if phase == "execute":
        for d in domains:
            for domain, task, path in jobs[d]:
                done[domain, task.id] = one(domain, task, path)
                progress([])
    progress([])
    if len(done) != 375:
        raise ValueError("Incomplete Tau3 run")
    print(100 * read(L / "tau3.json")["macro"])


if __name__ == "__main__":
    main()
