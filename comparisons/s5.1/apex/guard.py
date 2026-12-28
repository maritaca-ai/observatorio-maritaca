"""Use the unmodified Mercor loop, preinstalling its locked dependencies before isolation."""

import apex_loop_truncated_tools_agent as upstream
from apex_loop_truncated_tools_agent import ApexLoopTruncatedToolsAgent

# Harbor 1.1.3 mounts a root-owned project at the default path.
# Install only the reference repository's signed-off runner in a user-owned directory.
upstream._RUNNER_DIR = "/tmp/original-runner"
from prepare import BASE, MODEL, AIP, API, JAPI, EXTRA
import shlex, json


class Guarded(ApexLoopTruncatedToolsAgent):
    @property
    def extra_env(self):
        # The upstream adapter does not forward Harbor 0.20's extra_env into BaseAgent.
        return dict(
            OPENAI_API_KEY="local-bridge",
            OPENAI_API_BASE=API,
            OPENAI_BASE_URL=API,
            APEX_MODEL_EXTRA_ARGS=json.dumps(EXTRA, separators=(",", ":")),
        )

    async def setup(self, environment):
        await super().setup(environment)
        await environment.upload_file(
            source_path=str(BASE / "deps/venv.tar.gz"),
            target_path="/tmp/original-runner/venv.tar.gz",
        )
        r = await environment.exec(
            command='cd /tmp/original-runner && test -f runner_cli.py && tar xzf venv.tar.gz && uv sync --frozen --no-install-project && .venv/bin/python -c "import runner_cli"',
            timeout_sec=900,
        )
        if r.return_code != 0:
            raise RuntimeError(
                "Could not provision official frozen runner: " + str(r.return_code)
            )

    async def run(self, instruction, environment, context):
        if (
            self.model_name != "openai/" + MODEL
            or self._max_steps != 100
            or self._agent_timeout != 10800
        ):
            raise RuntimeError("Unexpected model, step or time limit")
        policy = environment.network_policy
        if policy.network_mode.value != "allowlist" or set(policy.allowed_hosts) != {
            AIP
        }:
            raise RuntimeError("Unconfined agent network policy")
        script = f"""
import os,json,urllib.request as u
assert json.loads(os.environ['APEX_MODEL_EXTRA_ARGS'])=={EXTRA!r}
assert os.environ['OPENAI_BASE_URL']=='{API}'
assert not os.environ.get('OPENROUTER_API_KEY')
for url in ('https://example.org','http://169.254.169.254/','{JAPI}/models'):
 try:u.urlopen(url,timeout=4)
 except u.HTTPError:raise RuntimeError('Unexpected accessible host')
 except OSError:continue
 raise RuntimeError('Network isolation failed')
assert json.load(u.urlopen('{API}/models',timeout=8))['data'][0]['id']=='{MODEL}'
"""
        r = await environment.exec(command="python3 -c " + shlex.quote(script))
        if r.return_code != 0:
            import re

            codes = re.findall(
                r"line ([0-9]+), in <module>", (r.stderr or "") + (r.stdout or "")
            )
            raise RuntimeError(
                "Endpoint or isolation check failed at probe lines " + repr(codes)
            )
        (self.logs_dir / "isolation-check.json").write_text(
            json.dumps(
                dict(model=MODEL, settings=EXTRA, allowed=[AIP], judge_access=False)
            )
        )
        return await super().run(instruction, environment, context)
