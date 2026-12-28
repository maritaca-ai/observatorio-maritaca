# Apply only to the disposable Harbor 0.22.0 environment.
from importlib.metadata import version
import sys, sysconfig

if version("harbor") != "0.22.0" or sys.prefix == sys.base_prefix:
    raise RuntimeError("Expected an isolated Harbor 0.22.0 venv")
P = sysconfig.get_path("purelib") + "/harbor/agents/installed/base.py"
t = open(P).read()
MARCA = "# n21-apt-archive"
if MARCA in t:
    print("ja corrigido")
    sys.exit(0)
old = 'command = f"apt-get update && apt-get install -y {package_args}"'
assert t.count(old) == 1, "trecho do apt nao encontrado (versao do Harbor diferente?)"
new = (
    'command = (f"(apt-get update && apt-get install -y {package_args}) || "  '
    + MARCA
    + "\n"
    '                       f"{{ grep -rl deb.debian.org/debian-security /etc/apt/sources.list /etc/apt/sources.list.d/ 2>/dev/null | xargs -r sed -i s#deb.debian.org/debian-security#archive.debian.org/debian-security#g; "\n'
    '                       f"apt-get -o Acquire::Check-Valid-Until=false update && apt-get install -y {package_args}; }}")'
)
t = t.replace(old, new)
open(P, "w").write(t)
print("corrigido")
