"""Harbor verifier-only mode for the five recorded environment repairs.

Require a fresh trial, keep the original submission byte-for-byte, and record
a digest for each file before invoking the native verifier.
"""

import os, hashlib, json, re
from pathlib import Path
import guard

HERE = Path(__file__).resolve().parent
TASK = os.environ["CASE_NAME"]
HTTP = "psf__requests-2317"
CPU = "scikit-learn__scikit-learn-14710"
if (
    TASK
    not in {HTTP, CPU, "psf__requests-1921", "psf__requests-1724", "psf__requests-1766"}
    or guard.tb
):
    raise ValueError("No recorded verifier repair for this task")
if TASK == CPU:
    from harbor.trial.trial import Trial

    verify = Trial._run_shared_verifier

    async def cpu_verify(self, **kwargs):
        self.config.verifier.env.update(
            OMP_NUM_THREADS="1", MKL_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1"
        )
        return await verify(self, **kwargs)

    Trial._run_shared_verifier = cpu_verify


async def replay(self, instruction, environment, context):
    async def run(script):
        response = await environment.exec(command="set -eu; cd /testbed; " + script)
        if response.return_code:
            raise RuntimeError("Failed verifier environment check")

    src = Path(os.environ["SUBMISSION"]).resolve()
    files = json.loads((src / "sha256.json").read_text())
    if not files:
        raise ValueError("Missing submission")
    for name, digest in files.items():
        f = src / "files" / name
        if (
            not re.fullmatch(r"(requests|sklearn)/[a-zA-Z0-9_./-]+\.py", name)
            or ".." in name
            or not f.resolve().is_relative_to(src / "files")
        ):
            raise ValueError("Expected model-edited source files")
        if hashlib.sha256(f.read_bytes()).hexdigest() != digest:
            raise ValueError("Changed submission")
        await run(f"test -f {name}; test ! -L {name}")
        await environment.upload_file(f, "/testbed/" + name)
    if TASK != CPU:
        await run(
            "test ! -L requests/cacert.pem; cp /etc/ssl/certs/ca-certificates.crt requests/cacert.pem"
        )
    if TASK == HTTP:
        await environment.upload_file(
            HERE.parent / ".cache/fixture.tar.gz", "/tmp/fixture.tar.gz"
        )
        await environment.upload_file(HERE / "fixture/hb_local.py", "/tmp/hb_local.py")
        await run(
            "cd /tmp; tar xzf fixture.tar.gz; "
            + (HERE / "fixture/start_hb.sh").read_text()
        )
    for name, digest in files.items():
        await run(f"sha256sum {name} | grep -q ^{digest}")
    (self.logs_dir / "replay.json").write_text(
        json.dumps(dict(task=TASK, files=files, agent_invoked=False))
    )


guard.original = replay
if __name__ == "__main__":
    guard.app()
