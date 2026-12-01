"""BLUEX criterion identity and strict scoring (criterion-ids-v2).

Judge decisions belong to rubric IDs, not to a verbatim echo of rubric prose.
Legacy decisions may be replayed only with exact labels or reviewed aliases.
Neither output order nor fuzzy similarity is used to assign decisions.
"""
import copy
import json
import time

REVISION = "criterion-ids-v2"


def criterion_ids(criteria):
    if not criteria or not all(isinstance(c, str) and c for c in criteria):
        raise ValueError("A nonempty rubric is required")
    return [f"c{i:03d}" for i in range(1, len(criteria) + 1)]


def identified_request(prompt, schema, criteria):
    ids = criterion_ids(criteria)
    schema = copy.deepcopy(schema)
    checks = schema["properties"]["criteria_checks"]
    checks.update(minItems=len(ids), maxItems=len(ids))
    checks["items"]["properties"]["criterion_id"] = {"type": "string", "enum": ids}
    checks["items"]["required"].append("criterion_id")
    prompt += (
        "\n\nIDENTIFICAÇÃO DOS CRITÉRIOS (não altera a rúbrica):\n"
        + "\n".join(f"Critério {i}: criterion_id={cid}" for i, cid in enumerate(ids, 1))
        + "\nRetorne exatamente uma decisão para cada criterion_id acima. "
        "Não omita, combine, divida ou substitua critérios. "
        "Mantenha criterion, is_met e justification; acrescente criterion_id.\n"
    )
    return prompt, schema


def align_checks(criteria, parsed, *, aliases=None):
    """Require a complete one-to-one assignment; aliases map old labels to IDs.

    Passing aliases explicitly opts into legacy mode, including {} for exact
    labels only. New judgments must supply IDs for every check.
    """
    ids = criterion_ids(criteria)
    raw = parsed.get("criteria_checks")
    if not isinstance(raw, list) or len(raw) != len(ids):
        raise ValueError("Missing or extra criterion decisions")
    if aliases is not None and len(set(criteria)) != len(criteria):
        raise ValueError("Legacy rubric has duplicate text; IDs are required")
    labels = dict(zip(criteria, ids))
    for label, cid in (aliases or {}).items():
        if cid not in ids or (label in labels and labels[label] != cid):
            raise ValueError("Invalid or conflicting reviewed alias")
        labels[label] = cid
    by_id = {}
    for check in raw:
        if not isinstance(check, dict) or type(check.get("is_met")) is not bool:
            raise ValueError("Criterion decision must be a JSON boolean")
        if not isinstance(check.get("justification"), str):
            raise ValueError("Criterion justification must be a string")
        cid = check.get("criterion_id")
        if aliases is not None and cid is None:
            cid = labels.get(str(check.get("criterion", "")).strip())
        if cid not in ids or cid in by_id:
            raise ValueError("Unknown, missing or duplicate criterion ID")
        by_id[cid] = check
    return [dict(criterion_id=cid, criterion=criterion,
                 is_met=by_id[cid]["is_met"],
                 justification=by_id[cid]["justification"], echoed=True)
            for cid, criterion in zip(ids, criteria)]


def rubric_score(checks):
    if not checks or any(type(c.get("is_met")) is not bool for c in checks):
        raise ValueError("Cannot score an empty or non-boolean rubric")
    return 10.0 * sum(c["is_met"] for c in checks) / len(checks)


def judge_item(item, *, client, model_name, prompt_builder, instructions,
               schema, judge_model="sabia-4", sleep=time.sleep):
    q, sub = item["question"], item["sub"]
    record = {"id": sub["id"], "question_id": q["question_id"],
              **{k: q[k] for k in ("university", "year", "subject")},
              "prompt": item["prompt"], "response": item["response"],
              "finish_reason": item["finish_reason"],
              "generation_error": item["error"], "judge_error": None,
              "scorer_revision": REVISION}
    if item["error"] or not (item["response"] or "").strip():
        return {**record, "criteria_checks": [], "score": 0.0}
    prompt = prompt_builder(q["question_text"], sub["label"], sub["text"],
                            sub["expected_answer"], sub["criteria"],
                            model_name, item["response"])
    prompt, schema = identified_request(prompt, schema, sub["criteria"])
    for attempt in range(3):
        try:
            response = client.responses.create(
                model=judge_model, instructions=instructions, input=prompt,
                text={"format": {"type": "json_schema", "name": "evaluation_result", "schema": schema}})
            checks = align_checks(sub["criteria"], json.loads(response.output_text))
            return {**record, "criteria_checks": checks, "score": rubric_score(checks),
                    "judge_attempts": attempt + 1}
        except Exception as exc:
            last_error = f"{type(exc).__name__}: {exc}"
            if attempt < 2:
                sleep(2 ** attempt)
    checks = [dict(criterion_id=cid, criterion=c, is_met=False,
                   justification="", echoed=False)
              for cid, c in zip(criterion_ids(sub["criteria"]), sub["criteria"])]
    return {**record, "criteria_checks": checks, "score": 0.0,
            "judge_error": last_error, "judge_attempts": 3}
