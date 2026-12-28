#!/usr/bin/env bash
set -euo pipefail
cd "${APEX_ROOT:-$(dirname "$0")/../.cache/apex}"
image=$(python -c 'import tomllib;from pathlib import Path;print(tomllib.loads(next(Path("staged/first").glob("*/task.toml")).read_text())["environment"]["docker_image"])')
test -d agent/apex_loop_truncated_tools_agent/runner_src
mkdir -p deps
install -d -o 10001 -g 10001 -m 0750 deps/build
docker run --rm --name original-deps --entrypoint /bin/sh -v "$PWD/agent/apex_loop_truncated_tools_agent/runner_src:/source:ro" -v "$PWD/deps/build:/out" "$image" -c '
set -eu
mkdir -p /tmp/original-runner;cd /tmp/original-runner
cp -R /source/. .
UV_OFFLINE=false UV_CACHE_DIR=/tmp/uv-cache uv sync --frozen --no-install-project
UV_OFFLINE=true uv sync --frozen --no-install-project
.vpython -c "import runner_cli"
tar czf /out/venv.tar.gz .venv
'
mv deps/build/venv.tar.gz deps/venv.tar.gz
sha256sum deps/venv.tar.gz
