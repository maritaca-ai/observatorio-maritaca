"""Confere a agregação do S5.1 em 28/12/2026. Só usa arquivos locais."""

import json, hashlib
import math
from pathlib import Path
from statistics import fmean

BASE = Path(__file__).resolve().parent
CAMBIO = 5.5501
CAMBIO_APEX = 5.652
CACHE = 0.90
CREDITO_BRL = 0.0003 * CAMBIO
CREDITOS_POR_LEITURA = 3.0502979737783074


def ler(nome):
    return json.loads((BASE / (nome + ".json")).read_text(encoding="utf-8"))


def conferir(condicao, detalhe):
    if not condicao:
        raise ValueError(detalhe)


def custo_brl(tokens):
    entrada, saida = tokens
    conferir(entrada >= 0 and saida >= 0, "Consumo negativo")
    return (entrada * ((1 - CACHE) * 0.50 + CACHE * 0.05) + saida * 2.50) / 1_000_000


def nota(base):
    metodo = base["metric"]
    if metodo == "accuracy":
        return 100 * base["correct"] / base["n"]
    if metodo == "macro_accuracy":
        return 100 * fmean(v / n for v, n in base["groups"].values())
    if metodo == "weighted_mean":
        return math.fsum(x * n for x, n in base["groups"]) / sum(
            n for _, n in base["groups"]
        )
    if metodo in ("macro", "mean_times_ten"):
        return fmean(base["values"]) * (10 if metodo == "mean_times_ten" else 1)
    raise ValueError(metodo)


def rubric(k, weights, r):
    if r["policy_zero"]:
        conferir(r["tries"] == 3 and r["score"] == 0, "Zero sem três falhas")
        return 0
    votes = r["votes"]
    conferir(
        len(votes) == len(weights) > 0 and set(votes) <= set("01"), "Votos inválidos"
    )
    score = (
        100
        * sum(w * int(v) for w, v in zip(weights, votes))
        / sum(w for w in weights if w > 0)
    )
    if k == "draco":
        score = max(0, score)
    conferir(math.isclose(score, r["score"], abs_tol=1e-8), "Nota divergente em " + k)
    return score


def calcular():
    for k, base in ler("evidence/checkpoint").items():
        custo = custo_brl(base["usage"]["regular"])
        if k == "marca_public":
            custo += CREDITO_BRL * (
                base["search_calls"] + CREDITOS_POR_LEITURA * base["read_calls"]
            )
        yield k, nota(base["basis"]), 1000 * custo / base["n"]
    for k, itens in ler("evidence/research").items():
        n = {"draco": 100, "researchrubrics": 101}[k]
        conferir(len(itens) == len({i["case_sha256"] for i in itens}) == n, k)
        for stage in ("initial", "retest", "informed"):
            rows = [i for i in itens if stage in i]
            conferir(
                len(rows) == ler("protocols")["benchmarks"][k]["stages"][stage]["n"],
                k + " " + stage,
            )
            for row in rows:
                rubric(k, row["weights"], row[stage])
        # A última rodada válida substitui a anterior, mesmo quando a nota cai.
        rodada = [i.get("informed", i.get("retest", i["initial"])) for i in itens]
        custos = [
            i["token_brl"] + CREDITO_BRL * (i["search_credits"] + i["read_credits"])
            for i in rodada
        ]
        yield k, fmean(i["score"] for i in rodada), 1000 * fmean(custos)
    for k, itens in ler("evidence/coding").items():
        n = {"swev": 500, "tb21": 77, "deepswe": 113}[k]
        conferir(len(itens) == len({i["tarefa_sha256"] for i in itens}) == n, k)
        conferir(all(i["nota"] in (0, 1) and i["tentativas"] >= 1 for i in itens), k)
        for item in itens:
            runs = item["execucoes"]
            conferir(
                len(runs) == item["tentativas"]
                and sum(t["selected"] for t in runs) == 1,
                "Seleção inválida",
            )
        yield (
            k,
            100 * sum(i["nota"] for i in itens) / n,
            1000 * fmean(custo_brl(i["tokens"]) for i in itens),
        )
    apex = ler("evidence/apex")
    tarefas = apex["tarefas"]
    conferir(len(tarefas) == 240 and sum(map(len, tarefas.values())) == 954, "APEX")
    config = ler("apex/config")["tasks"]
    for slug, row in config.items():
        votes = tarefas[hashlib.sha256(slug.encode()).hexdigest()]
        conferir(len(votes) == len(row["criteria"]) and set(votes) <= {0, 1}, slug)
    conferir(
        len(set(apex["verifier_only"])) == 2
        and set(apex["verifier_only"]) <= tarefas.keys(),
        "APEX regrades",
    )
    # A prévia converteu o custo em reais para dólares e depois para reais a taxas diferentes.
    valor = custo_brl(apex["tokens"]) * 1000 / len(tarefas)
    yield (
        "apex11",
        100 * fmean(fmean(v) for v in tarefas.values()),
        valor / CAMBIO_APEX * CAMBIO,
    )


def verify():
    manifest = ler("manifest")["sha256"]
    required = {
        "results.json",
        "protocols.json",
        "evidence/apex.json",
        "evidence/coding.json",
        "evidence/research.json",
        "evidence/checkpoint.json",
        "coding/config.json",
        "apex/config.json",
    }
    conferir(required <= manifest.keys(), "Manifesto incompleto")
    for name, expected in manifest.items():
        file = (BASE / name).resolve()
        conferir(
            file.is_relative_to(BASE)
            and hashlib.sha256(file.read_bytes()).hexdigest() == expected,
            name,
        )
    refs = ler("results")["results"]
    atuais = {k: (s, c) for k, s, c in calcular()}
    conferir(
        atuais.keys() == refs.keys() == ler("protocols")["benchmarks"].keys()
        and len(refs) == 16,
        "Lista de benchmarks",
    )
    for k, (s, c) in atuais.items():
        for value, key in [(s, "score"), (c, "brl_per_1000")]:
            conferir(
                math.isclose(value, refs[k][key], abs_tol=1e-7, rel_tol=1e-10),
                (k, key, value, refs[k][key]),
            )
    return atuais


def main():
    rows = verify()
    print(f"{'S5.1 xhigh':<27} {'Nota':>7} {'R$/mil':>10}")
    for key, ref in ler("results")["results"].items():
        score, cost = rows[key]
        print(f"{ref['name']:<27} {score:7.2f} {cost:10.2f}")
    print(
        f"{'Média dos 16 benchmarks':<27} {fmean(s for s, c in rows.values()):7.2f} {fmean(c for s, c in rows.values()):10.2f}"
    )
    print(
        f"APEX em reais sem conversão intermediária: R$ {custo_brl(ler('evidence/apex')['tokens']) * 1000 / 240:.2f}/mil"
    )


if __name__ == "__main__":
    main()
