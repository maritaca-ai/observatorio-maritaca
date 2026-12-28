# Nove benchmarks PT-BR e τ³

A execução original usou um checkpoint BF16 do S5.1 com o perfil de [protocols.json](../protocols.json). A interface esperada é compatível com Chat Completions e aceita `chat_template_kwargs`, `top_k`, `min_p` e `repetition_penalty`. Configure `S51_BASE_URL` com a base do servidor, incluindo o caminho até antes de `/chat/completions`. Use `S51_MODEL` para o nome servido e `S51_CHECKPOINT_KEY` se houver autenticação. Um endpoint comercial com outros parâmetros pode produzir resultados diferentes.

## Preparação de PT-BR

Use um clone completo do Observatório. A partir de `comparisons/s5.1`, extraia os nove forks na revisão fixada, com a correção de critérios do BLUEX. O destino precisa estar vazio na primeira execução. A preparação reconstrói os recortes textuais do ENEM e BLUEX a partir dos dados públicos, baixa os demais insumos permitidos pelos autores e valida os hashes. O acesso às fontes pode depender de suas condições de uso.

```bash
set -e
python3.13 -m venv .venv-pt
source .venv-pt/bin/activate
python -m pip install -r checkpoint/requirements.txt
python prepare_harness.py
python checkpoint/inputs.py six
python checkpoint/inputs.py legal
python checkpoint/inputs.py marca
for b in enade_qa enem_vl broverbs conduta_bench bluex_v2 prosa_pt oab_bench_full magis_bench marca_public
do
  python checkpoint/run.py "$b" prepare
done
```

Os seis primeiros testes compartilham o carregador e usam janela de 262.144 tokens. Prepare os dados jurídicos antes do MARCA. OAB, MAGIS e MARCA usaram janela de um milhão. O limite de saída é de 65.536 tokens por chamada. OAB e MAGIS usam temperatura 0,7. Os demais usam 1,0. O BRoverbs fixa a [revisão do extrator](https://github.com/PoETaV2/PoETaV2/tree/f9d8eb0211ed2281f5acdff0e909d8434908c9ba). O MARCA recompõe as 15 listas de critérios dinâmicos a partir das [contagens históricas](marca_counts.json) e valida o hash das 104 perguntas com seus critérios.

## Geração e julgamento

Use o identificador de cada teste da lista anterior. Por exemplo, para OAB com o servidor configurado e acesso ao juiz via `OPENROUTER_API_KEY`, execute os três comandos abaixo. Os arquivos de respostas e julgamentos ficam em `runs/checkpoint`.

```bash
python checkpoint/run.py oab_bench_full generate
python checkpoint/run.py oab_bench_full judge
python checkpoint/run.py oab_bench_full score
```

| Testes | Avaliação |
|---|---|
| ENEM, ENADE e BRoverbs | Correção local durante a geração |
| Conduta e BLUEX | Juízes históricos Sabiá-4-Thinking e Sabiá-4 com `MARITACA_API_KEY` |
| Prosa e MARCA | GPT-4.1 via OpenRouter. MARCA usa também `SERPER_API_KEY` para as ferramentas de geração |
| OAB e MAGIS | GPT-5.2 e Claude Opus 4.6 com esforço alto via OpenRouter |

A indisponibilidade de uma versão histórica impede repetir aquele julgamento com o mesmo modelo. O verificador offline continua disponível.

## τ³

Use um ambiente separado com as dependências do Sierra e o sandbox exigido por Banking Knowledge. Prepare o ambiente de 262.144 tokens e configure `OPENROUTER_API_KEY` para o simulador GPT-4.1 e o serviço de embeddings. Execute em máquina isolada, sem acesso a dados privados no sandbox.

```bash
set -e
git clone https://github.com/sierra-research/tau2-bench.git .cache/sierra
git -C .cache/sierra checkout fc0055dc4e0a316c3f83133267fbd6faaa770992
(cd .cache/sierra && uv sync --frozen --python 3.13)
.cache/sierra/.venv/bin/python checkpoint/tau3.py prepare
.cache/sierra/.venv/bin/python checkpoint/tau3.py execute
.cache/sierra/.venv/bin/python checkpoint/tau3.py score
```

O [adaptador](taubackend.py) mantém os modelos do candidato, usuário e embeddings separados. São 375 tarefas em quatro domínios, uma tentativa, até 200 passos, semente 300 e semente da simulação 626729. Uma falha de infraestrutura ou do usuário simulado sem recompensa exige inspeção. A nota só aparece quando todas as tarefas têm resultado.
