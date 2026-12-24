"""Keep all evidence until the actual template approaches the million-token window."""
import json,httpx,asyncio
from pathlib import Path
from .core import digest,freeze,read_json
BUDGET=1000000-131072-4096
async def count(messages,tools,model,folder):
    # Hosted endpoints: use the last measured provider token count, then a
    # conservative byte bound for newly appended tool messages and framing.
    turn=int(folder.name)
    previous=folder.parent/f'{turn-1:04d}'/'result.json'
    if turn<1 or not previous.exists():raise RuntimeError("Missing provider usage")
    data=read_json(previous)['response']
    u=data['usage']
    n=u['prompt_tokens']+u['completion_tokens']
    last=max(i for i,m in enumerate(messages) if m['role']=='assistant')
    extra=messages[last+1:]
    return n+len(json.dumps(extra,ensure_ascii=False).encode())+64*(len(extra)+1)
async def fit(messages,tools,model,folder):
    # The byte count is only a fast path. The threshold itself never finalizes a task.
    raw=len(json.dumps(messages,ensure_ascii=False).encode())
    if raw<760000:return messages,False
    fn=folder/'context.json'
    source=digest(messages)
    if fn.exists():
        saved=read_json(fn)
        assert saved['source']==source
        if not saved['finalize']:return messages,False
        prior=read_json(folder/'request.json') if (folder/'request.json').exists() else None
        if prior:
            assert prior['tool_choice']=='none'
            return prior['messages'][:-1],True
    initial=await count(messages,tools,model,folder)
    current=initial
    result=[dict(m) for m in messages]
    trimmed=0
    if current>BUDGET:
        async def retained_bound():
            # New tool replies were budgeted at one token per serialized byte.
            # Recount those bytes after each trim. The previous turn's provider
            # usage already includes older replies, so retain the conservative
            # estimate for savings in prior history.
            prior_bound=max(0,initial-(raw-len(json.dumps(result,ensure_ascii=False).encode()))//8)
            return min(prior_bound,await count(result,tools,model,folder))
        for i,m in enumerate(result):
            if m['role']!='tool' or len(m.get('content',''))<512:continue
            m['content']=m['content'][:256]+'\n[Source excerpt truncated to fit the model context. Full source was retrieved earlier.]'
            trimmed+=1
            if trimmed%4==0:
                current=await retained_bound()
                if current<=BUDGET:break
        if current>BUDGET:current=await retained_bound()
        if current>BUDGET:raise ValueError('Review provider context before finalizing')
    freeze(fn,dict(source=source,serialized_bytes=raw,initial_upper_estimate=initial,retained_estimate=current,trimmed=trimmed,finalize=initial>BUDGET))
    return result,initial>BUDGET
