# Programação

Use Linux, Docker e ambientes de teste descartáveis. Os agentes executam código dentro dos contêineres. Mantenha o acesso ao host, aos dados do operador e às credenciais bloqueado. Todos os comandos partem de `comparisons/s5.1`. A [configuração](config.json) registra versões, limites e amostragem.

## Preparar os dados e validar a seleção

```bash
set -e
mkdir -p .cache
git clone --filter=blob:none --no-checkout https://github.com/laude-institute/harbor-datasets.git .cache/swe
git -C .cache/swe sparse-checkout set datasets/swebench-verified
git -C .cache/swe checkout 86723674f04e4209ac479d0fb75d9d9f44b4377e
git clone https://github.com/harbor-framework/terminal-bench-2-1.git .cache/tb
git -C .cache/tb checkout 12b7565679ce5006230b820666353673a133db93
deep=$(bash coding/setup.sh)
swe=.cache/swe/datasets/swebench-verified
tb=.cache/tb/tasks
python3.13 coding/run.py swev plan --tasks "$swe"
python3.13 coding/run.py tb21 plan --tasks "$tb"
python3.13 coding/run.py deepswe plan --tasks "$deep/deep-swe/tasks"
```

O plano valida a seleção e mostra o primeiro job sem executar agentes. A seleção usa o SHA-256 do nome do diretório da tarefa em UTF-8. Os arquivos de SWE e Terminal-Bench têm hashes por tarefa. DeepSWE exige o checkout limpo na revisão declarada. O plano de SWE parte do conjunto original. Ao executar, o adaptador cria uma cópia com rede do agente restrita ao intermediário.

## Intermediário local

Em um terminal com o [ambiente de testes](../README.md#testes-locais), execute `python bridge.py coding` com `MARITACA_API_KEY`. O serviço aceita o alias local `s51` e faz chamadas ao S5.1 xhigh, preservando a continuidade das ferramentas. Escuta apenas em 127.0.0.1:19854. Encaminhe a porta somente da rede isolada dos contêineres para esse serviço, por exemplo com um encaminhamento privado no gateway Docker. O endereço visto pelos agentes é `http://172.17.0.1:19854` por padrão, configurável com `--bridge`. O runner e o intermediário precisam compartilhar `runs/receipts` ou o diretório indicado em `S51_RECEIPTS`. O serviço não autentica clientes. Nunca exponha a porta publicamente.

## Executar e pontuar

Use um ambiente descartável para Harbor 0.22.0. O primeiro ajuste trata repositórios Debian arquivados. O segundo exige a aplicação das políticas de saída mesmo sob carga. O [controle de rede](guard.py) testa o isolamento antes de executar o OpenCode. O ambiente precisa oferecer suporte às políticas de rede do Harbor.

```bash
set -e
uv venv .venv-harbor --python 3.12
uv pip install --python .venv-harbor/bin/python harbor==0.22.0
py=.venv-harbor/bin/python
"$py" coding/patch_harbor_apt.py
"$py" coding/patch_harbor_egress.py
"$py" coding/run.py swev execute --tasks "$swe"
"$py" coding/run.py swev score --tasks "$swe"
"$py" coding/run.py tb21 execute --tasks "$tb"
"$py" coding/run.py tb21 score --tasks "$tb"
"$py" coding/run.py deepswe execute --tasks "$deep/deep-swe/tasks" --pier "$deep/pier/.venv/bin/python"
"$py" coding/run.py deepswe score --tasks "$deep/deep-swe/tasks"
```

Use `--limit 1` com `execute` para testar uma tarefa. O comando completo aproveita decisões já salvas. O modo `score` exige a seleção completa. Cada job tem uma tentativa nativa. O controlador aceita a primeira saída válida. Três saídas inválidas consecutivas geram zero. Se faltar recompensa, recibo ou confirmação de conclusão, o processo para para inspeção. Preserve o diretório da tentativa e investigue a infraestrutura antes de retomá-la. A execução local é serial.

O OpenCode 1.19.6 usou 250 passos em SWE, 100 no Terminal-Bench, compactação automática e contexto de 262.144 tokens. O DeepSWE usou mini-swe-agent 2.4.6, 500 passos e contexto de um milhão. Só alterações no HEAD entram na entrega do DeepSWE. O [patch do Pier](pier-runtime.patch) preserva o sufixo de instruções, limites de CPU, loopback IPv6, montagem de logs, isolamento do verificador e alocação de sub-redes. A [licença do Pier](LICENSE.pier) acompanha o patch.

## Retentativas e reverificações

Em [evidence/coding.json](../evidence/coding.json), `execucoes` registra chamadas, erros e a decisão selecionada por tarefa. Os identificadores internos foram removidos. São 27 tentativas adicionais no SWE, 14 no Terminal-Bench e sete no DeepSWE. Os marcadores podem se sobrepor.

- `recovery_manifest` identifica recuperações operacionais e `receipt_recovered` a recuperação de um registro. Os registros históricos não explicam individualmente todas as intervenções manuais.
- `invalid_output_original` indica uma saída inválida. `zero_three_invalid` identifica o zero após três falhas.
- `verifier_tls_http` cobre quatro tarefas do Requests. A verificação reutilizou os certificados da imagem. Em `psf__requests-2317`, a referência também falhou com o redirecionamento externo. O verificador usou uma instância local de HTTPBin. `verifier_replay` registra a reverificação de `scikit-learn__scikit-learn-14710` com uma CPU.

Para repetir só a verificação, mantenha em `$submission/<tarefa>/files/` os arquivos editados originais, com caminhos relativos ao repositório, e em `sha256.json` dessa tarefa o mapa de caminhos para hashes SHA-256. Valide o ambiente contra a referência antes de aceitar qualquer reparo. Para o caso HTTPBin, prepare a dependência com `bash coding/fixture/build.sh`. Execute `"$py" coding/run.py swev execute --tasks "$swe" --replay "$submission/<tarefa>"` substituindo o nome da tarefa. O [replay](replay.py) grava a verificação separadamente, sem substituir a decisão nem fazer nova inferência. O intermediário precisa estar ativo para a checagem da rede.
