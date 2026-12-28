from pathlib import Path


def job_config(
    tasks: Path,
    output: Path,
    names: list[str],
    model: str,
    effort: str,
    base_url: str,
    concurrency: int,
    timeout: float,
    model_kwargs: dict,
) -> dict:
    # Credentials are inherited at runtime, never serialized in job.json.
    kwargs = {"max_tokens": 65536, "timeout": timeout, **model_kwargs}
    if effort:
        kwargs["reasoning_effort"] = effort
    return {
        "job_name": "native",
        "jobs_dir": str(output / "jobs"),
        "n_attempts": 1,
        "n_concurrent_trials": concurrency,
        "retry": {"max_retries": 0},
        "environment": {"type": "docker", "delete": True},
        "datasets": [{"path": str(tasks), "task_names": names}],
        "agents": [
            {
                "name": "mini-swe-agent",
                "model_name": "openai/" + model,
                "env": {
                    "OPENAI_BASE_URL": base_url,
                    "MSWEA_MODEL_RETRY_STOP_AFTER_ATTEMPT": "3",
                },
                "kwargs": {
                    "version": "2.4.6",
                    "model_class": "litellm",
                    "cost_limit": 0,
                    "extra_python_packages": ["litellm==1.112.0"],
                    "config_yaml": "agent:\n  step_limit: 500\n  cost_limit: 0\nmodel:\n  cost_tracking: ignore_errors\n",
                    "model_kwargs": kwargs,
                },
            }
        ],
    }
