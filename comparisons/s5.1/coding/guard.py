"""Install dependencies before agent start. Deny egress except the model and TB package sources."""

import os, shlex
from harbor.agents.installed.opencode import OpenCode
from harbor.models.task.config import NetworkPolicy, NetworkMode

original = OpenCode.run
orig_exec = OpenCode.exec_as_agent
tb = os.environ["BENCHMARK"] == "tb"
packages = """archive.ubuntu.com *.archive.ubuntu.com security.ubuntu.com ports.ubuntu.com old-releases.ubuntu.com
deb.debian.org security.debian.org archive.debian.org cdn-fastly.deb.debian.org debian.map.fastlydns.net
pypi.org files.pythonhosted.org pypi.python.org pythonhosted.org bootstrap.pypa.io
cran.r-project.org cloud.r-project.org *.r-project.org rstudio.com
registry.npmjs.org registry.yarnpkg.com nodejs.org static.rust-lang.org index.crates.io static.crates.io
packages.microsoft.com download.pytorch.org *.pytorch.org *.anaconda.org repo.anaconda.com
ftp.gnu.org *.gnu.org mirrors.kernel.org go.dev proxy.golang.org sum.golang.org
dl-cdn.alpinelinux.org packages.ubuntu.com ftp.debian.org snapshot.debian.org
dl.google.com download.java.net repo.maven.apache.org repo1.maven.org""".split()
extras = {
    "build-pmars": "www.koth.org www.ibiblio.org",
    "build-pov-ray": "www.povray.org ftp.povray.org www.filewatcher.com",
    "compile-compcert": "compcert.org www.compCert.org opam.ocaml.org coq.inria.fr",
    "train-fasttext": "dl.fbaipublicfiles.com",
    "caffe-cifar-10": "www.cs.toronto.edu caffe.berkeleyvision.org",
    "extract-moves-from-video": "youtube.com www.youtube.com *.googlevideo.com youtu.be *.ytimg.com",
}


async def run_command(self, environment, command, env=None, **kw):
    if tb and env and "OPENCODE_FAKE_VCS" in env:
        env = env.copy()
        env.pop("OPENCODE_FAKE_VCS", None)
        env.update(OPENCODE_DISABLE_MODELS_FETCH="1", OPENCODE_DISABLE_AUTOUPDATE="1")
    return await orig_exec(self, environment, command, env=env, **kw)


OpenCode.exec_as_agent = run_command


async def guarded(self, instruction, environment, context):
    name = os.environ["CASE_NAME"]
    allow = [os.environ["BRIDGE_HOST"]]
    if tb:
        allow += packages + extras.get(name, "").lower().split()
        if name in (
            "hf-model-inference",
            "mteb-leaderboard",
            "mteb-retrieve",
            "count-dataset-tokens",
            "sam-cell-seg",
            "train-fasttext",
            "reshard-c4-data",
            "pytorch-model-cli",
        ):
            allow += "huggingface.co *.huggingface.co *.hf.co *.xethub.hf.co".split()
        if name in (
            "build-cython-ext",
            "build-pov-ray",
            "compile-compcert",
            "sam-cell-seg",
            "caffe-cifar-10",
            "make-doom-for-mips",
            "modernize-scientific-stack",
            "build-pmars",
            "pytorch-model-recovery",
            "fix-ocaml-gc",
            "install-windows-3.11",
            "rstan-to-pystan",
            "mcmc-sampling-stan",
        ):
            allow += "github.com codeload.github.com raw.githubusercontent.com objects.githubusercontent.com release-assets.githubusercontent.com".split()
    policy = NetworkPolicy(network_mode=NetworkMode.ALLOWLIST, allowed_hosts=allow)
    await environment._apply_network_policy(policy)
    environment._network_policy = policy
    url = os.environ["PILOT_URL"] + "/models"
    blocked = ["http://169.254.169.254/", "https://example.com/"]
    if not tb:
        blocked += ["https://github.com", "https://pypi.org/simple/"]
    code = (
        "set -eu; command -v curl >/dev/null; for url in "
        + " ".join(blocked)
        + '; do if curl -s -o /dev/null --connect-timeout 3 --max-time 5 "$url"; then echo open; exit 42; fi; done; '
    )
    if tb and name == "adaptive-rejection-sampler":
        code += "apt-get -o Acquire::Retries=2 -o APT::Update::Error-Mode=any update -qq >/dev/null 2>&1 && apt-cache show r-base-core >/dev/null 2>&1 || { echo packages-unavailable; exit 43; }; "
    code += "curl -fsS --max-time 20 " + shlex.quote(url)
    r = await environment.exec(command=code)
    (self.logs_dir / "network-check.txt").write_text((r.stdout or "")[:150])
    if r.return_code or os.environ["PILOT_MODEL"] not in (r.stdout or ""):
        raise RuntimeError("Sandbox preflight failed")
    return await original(self, instruction, environment, context)


OpenCode.run = guarded
# This native verifier spawns two local PyTorch ranks on a one-CPU container.
# Set the verifier's CPU threading only. Leave agent, test files and timeouts unchanged.
if tb and os.environ.get("CASE_NAME") == "torch-pipeline-parallelism":
    from harbor.trial.trial import Trial

    _verify = Trial._run_shared_verifier

    async def one_cpu_verify(self, **kwargs):
        self.config.verifier.env.update(
            OMP_NUM_THREADS="1",
            MKL_NUM_THREADS="1",
            OPENBLAS_NUM_THREADS="1",
            GLOO_SOCKET_IFNAME="lo",
            PYTEST_ADDOPTS="-vv --tb=short",
        )
        return await _verify(self, **kwargs)

    Trial._run_shared_verifier = one_cpu_verify
from harbor.cli.main import app

if __name__ == "__main__":
    app()
