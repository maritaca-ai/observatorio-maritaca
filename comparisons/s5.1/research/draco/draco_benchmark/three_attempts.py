from pathlib import Path
from .core import read_json, digest


def verify_decision(root,name,row):
    policy=row.get('retry_policy')
    if not policy:
        if row.get('policy_zero'):raise ValueError('Missing automatic zero evidence')
        return False
    folder=root/'reruns'/name
    saved=read_json(folder/'decision.json')
    if saved!=dict(policy,selected_sha256=digest(row)) or policy['case_id']!=row['case_id']:
        raise ValueError('Selected answer or policy changed')
    zero=bool(row.get('policy_zero'))
    n=policy['attempts']
    if (zero!=policy['zero'] or n not in (2,3) or (zero and n!=3)
            or policy['selected_attempt']!=(None if zero else n)
            or len(policy['failures'])!=(n if zero else n-1)):
        raise ValueError('Invalid attempt history')
    for i,x in enumerate(policy['failures'],1):
        trial=folder/str(i)
        path=(trial/x['receipt']).resolve()
        if path.parents[1]!=(trial/'generation_attempts'/name).resolve():raise ValueError('Receipt path mismatch')
        rec=read_json(path)
        if digest(rec)!=x['sha256']:raise ValueError('Receipt changed')
        choice=rec['response']['choices'][0];message=choice.get('message') or {}
        if not (choice.get('finish_reason') in ('length','content_filter') or message.get('refusal') or
                (choice.get('finish_reason')=='stop' and not (message.get('content') or '').strip() and not message.get('tool_calls'))):
            raise ValueError('Cannot discard a valid answer')
    if zero:
        if row['text']!='' or row['text_sha256']!=digest(''):raise ValueError('Invalid automatic zero')
    elif read_json(folder/str(n)/'answers'/(name+'.json'))!={k:v for k,v in row.items() if k!='retry_policy'}:
        raise ValueError('Selected retry does not match successful receipt')
    return zero
