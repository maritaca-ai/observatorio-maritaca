# APEX-Agents v1.1

A partir de `comparisons/s5.1`, use uma máquina Linux isolada com Docker, acesso ao Harbor Hub e espaço para as imagens dos 31 ambientes. [config.json](config.json) contém o digest do conjunto, os 240 identificadores e hashes de tarefas, a ordem dos 954 critérios, os parâmetros do agente, a revisão do código e o juiz.

## Preparar

```bash
set -e
uv venv .venv-apex --python 3.12
uv pip install --python .venv-apex/bin/python harbor==0.20.0
source .venv-apex/bin/activate
export APEX_ROOT="$PWD/.cache/apex"
mkdir -p "$APEX_ROOT/data"
git clone https://github.com/Mercor-Intelligence/apex_loop_truncated_tools_agent.git "$APEX_ROOT/agent"
git -C "$APEX_ROOT/agent" checkout 657bf9f4232c116f343d5b547e2a2e37f276bb78
harbor datasets download mercor/apex-agents-1-1@1.1.3 --output-dir "$APEX_ROOT/data"
python apex/prepare.py
python apex/prepare.py --stage
bash apex/freeze_runner.sh
```

Os diretórios de tarefas devem estar em `$APEX_ROOT/data/apex-agents-1-1/<tarefa>/task.toml`. O preparador verifica o conteúdo de cada diretório e o agente antes de criar a cópia isolada. A etapa de dependências usa o ambiente da primeira tarefa e exige permissão para preparar o diretório de trabalho do usuário 10001.

## Isolar agente e juiz

Inicie dois processos no [ambiente de testes](../README.md#testes-locais), fora dos contêineres. O primeiro usa `MARITACA_API_KEY`, o segundo usa `OPENROUTER_API_KEY`.

| Processo | Endereço local | Encaminhamento privado visto pelo contêiner |
|---|---|---|
| `python bridge.py agent51` | 127.0.0.1:19853 | 192.0.2.53:19853 |
| `python bridge.py judge` | 127.0.0.1:19852 | 192.0.2.52:19852 |

Configure os dois encaminhamentos na rede isolada da máquina de avaliação. Os endereços reservados distinguem as políticas de saída. As portas não têm autenticação e devem ficar acessíveis apenas ao respectivo contêiner. A [checagem de isolamento](guard.py) exige que o agente consiga acessar o próprio modelo e bloqueia o acesso ao juiz e à rede externa. As chaves reais ficam somente nos intermediários.

## Executar

No ambiente do Harbor, rode a primeira tarefa e confira o verificador antes de iniciar as outras 239. Cada tarefa tem uma tentativa. O agente da Mercor usa até 100 passos e 10.800 segundos. O S5.1 usa esforço xhigh e até 65.536 tokens de saída. O juiz é DeepSeek V4.1 Flash via OpenRouter com temperatura 0,1.

```bash
python apex/run.py first 1
python apex/audit.py
python apex/run.py rest 8
python apex/audit.py --full
```

Exija `complete=true`, 240 resultados válidos e ausência de erros antes de usar `score.mean_score` multiplicado por 100. Para repetir apenas um verificador que terminou sem produzir recompensa, execute `python apex/regrade.py NOME_DA_TENTATIVA LOTE` no mesmo ambiente. O código confere os hashes dos artefatos e da trajetória e recusa uma nova avaliação quando já existe nota válida. As duas reverificações originais estão identificadas em [evidence/apex.json](../evidence/apex.json). As chaves são os hashes SHA-256 dos nomes dos diretórios e os votos seguem a ordem do manifesto.
