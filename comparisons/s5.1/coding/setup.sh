#!/usr/bin/env bash
# Public upstreams, isolated cache; the lock includes the runtime recipe hash.
set -euo pipefail
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
cache=${DEEPSWE_CACHE:-${HOME}/.cache/maritaca-deepswe}
mkdir -p "$cache"
exec 9>"$cache/setup.lock"
flock -w 1800 9
recipe=$(sha256sum "$here/pier-runtime.patch" "$here/setup.sh" | sha256sum | cut -d' ' -f1)
root="$cache/$recipe"
if [ ! -f "$root/.complete" ]; then
    if [ -e "$root" ]; then
        echo "Incomplete DeepSWE installation at $root; inspect it before retrying." >&2
        exit 1
    fi
    # A failed installation is kept for inspection; rebuild in a fresh directory.
    stage=$(mktemp -d "$cache/build.XXXXXX")
    git clone -q https://github.com/datacurve-ai/pier.git "$stage/pier"
    git -C "$stage/pier" checkout -q 0c802fc067a425345b24d1c69411aa98acf61a1d
    git -C "$stage/pier" apply --check "$here/pier-runtime.patch"
    git -C "$stage/pier" apply "$here/pier-runtime.patch"
    git clone -q https://github.com/datacurve-ai/deep-swe.git "$stage/deep-swe"
    git -C "$stage/deep-swe" checkout -q 0b9fabbb63b9104d678fe965e1632f2dd9eaa2ea
    # Move before creating the venv: entrypoint shebangs contain its absolute path.
    mv "$stage" "$root"
    (cd "$root/pier" && uv sync --frozen --no-dev --python 3.12) >&2
    printf '%s\n' "$recipe" > "$root/.complete"
fi
printf '%s\n' "$root"
