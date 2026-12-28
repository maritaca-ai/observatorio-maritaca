# Apply only to the disposable Harbor 0.22.0 environment.
from importlib.metadata import version
import sys, sysconfig

if version("harbor") != "0.22.0" or sys.prefix == sys.base_prefix:
    raise RuntimeError("Expected an isolated Harbor 0.22.0 venv")
H = sysconfig.get_path("purelib") + "/harbor/environments/"
P = H + "docker/docker.py"
t = open(P).read()
M = "# n21-egress-sempre"
if M in t:
    print("sonda: ja corrigido")
else:
    a = '        ``/proc/config.gz`` is not available on every host; when it is absent the\n        probe script exits successfully and we optimistically continue.\n        """\n'
    assert t.count(a) == 1, "trecho da sonda nao encontrado"
    open(P, "w").write(t.replace(a, a + "        return True  " + M + "\n"))
    print("sonda: corrigido")
B = H + "base.py"
b = open(B).read()
MB = "# n21-policy-sempre"
# 08/12 03:45: DESFAZ a 2a correcao (aplicar sempre a regra do agente): nesta versao a instalacao do OpenCode roda DENTRO da fase do agente, entao
# a allowlist aplicada pelo Harbor no inicio da fase quebrava a instalacao (apt/nvm sem rede). A regra e aplicada pelo guarda do swev_roda.sh
# quando o processo do agente (opencode --model=... run) aparece, ou seja, depois da instalacao.
orig = "        self.validate_network_policy_support(network_policy)\n        if network_policy == self._network_policy:\n            return\n"
mod = (
    "        self.validate_network_policy_support(network_policy)\n        "
    + MB
    + " (aplica sempre; o atalho pulava a regra do agente)\n"
)
if mod in b:
    open(B, "w").write(b.replace(mod, orig))
    print("set_network_policy: correcao desfeita (original restaurado)")
else:
    print("set_network_policy: original")
