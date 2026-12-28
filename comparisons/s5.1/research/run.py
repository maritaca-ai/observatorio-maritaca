"""S5.1 research protocol. Explicit phases for preparation, generation, grading and offline scoring."""
import argparse
import asyncio
import hashlib
import fcntl
import os
import sys
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE/'draco'))
from draco_benchmark import core, runner
from draco_benchmark.core import read_json, digest, freeze
from draco_benchmark.research import PROTOCOL
from draco_benchmark.three_attempts import verify_decision
from rr import evaluate as rr

MODELS = {
    's51': ('S5.1', 'xhigh', 65536, None),
    's5': ('S5', 'xhigh', 65536, None),
    'ds1214': ('deepseek/deepseek-v4.1-flash-1214', 'max', 131072, 'deepseek'),
    'haiku': ('anthropic/claude-haiku-5.5', 'max', 128000, 'anthropic'),
    'luna': ('openai/gpt-6-luna', 'max', 128000, 'openai'),
}
EXCEPTIONS = read_json(HERE/'haiku-third-attempt.json')
JUDGE = dict(model='S5', provider='maritaca', effort='xhigh', max_tokens=8192)
LABEL = 's5-xhigh'


def settings(args, cid='', attempt=1):
    model, effort, limit, upstream = MODELS[args.model]
    if args.model == 'haiku' and attempt == 3 and digest(cid) in EXCEPTIONS[args.benchmark]:
        effort = 'xhigh'
    return SimpleNamespace(
        model=model, reasoning_effort=effort, max_tokens=limit,
        provider='openrouter' if upstream else 'openai', openrouter_provider=upstream,
        base_url='https://openrouter.ai/api/v1' if upstream else 'https://chat.maritaca.ai/api',
        api_key_env='OPENROUTER_API_KEY' if upstream else 'MARITACA_API_KEY',
        search_api_key_env='SERPER_API_KEY', cache=args.inputs/'researchrubrics',
        context_length=1000000, context_reserve=4096, workers=args.workers,
        judge_workers=args.judge_workers, timeout=21600,
    )


def config(b, a):
    if b == 'researchrubrics':
        return rr.generation_config(a)
    result = dict(model=a.model, provider=a.provider, effort=a.reasoning_effort,
                  max_tokens=a.max_tokens, base_url=a.base_url, research=True,
                  research_backend='serper', research_protocol=PROTOCOL)
    if a.openrouter_provider:
        result['openrouter_provider'] = a.openrouter_provider
    return result


def dataset(b, inputs):
    if b == 'draco':
        return core.load_dataset(inputs/'draco/test.jsonl')[0]
    return rr.load_inputs(inputs/'researchrubrics')[0]


def identity(b, case, model):
    if b == 'draco':
        return case['id'], core.report_id(case['id'], model)
    return case['sample_id'], core.safe_name(case['sample_id'])


def invalid_response(response):
    choice = (response.get('choices') or [{}])[0]
    msg = choice.get('message') or {}
    reason = choice.get('finish_reason')
    if reason == 'length':
        return 'output_limit'
    if reason == 'content_filter' or msg.get('refusal'):
        return 'content_filter'
    if reason == 'stop' and not msg.get('tool_calls') and not (msg.get('content') or '').strip():
        return 'empty_answer'
    return None


def recovered_on_same_turn(path, packet):
    for other in sorted(path.parent.glob('????.json')):
        if other <= path:
            continue
        later = read_json(other)
        if later.get('status') != 'ok' or not all(
            packet.get(k) == later.get(k) for k in ('provider', 'base_url', 'endpoint', 'request')
        ):
            continue
        response = later.get('response') or {}
        if response.get('model') == packet['request']['model'] and not invalid_response(response):
            choice = (response.get('choices') or [{}])[0]
            if choice.get('finish_reason') in ('stop', 'tool_calls'):
                return True
    return False


def invalid_receipt(folder, name, model):
    # A transport failure has no semantic finish reason and cannot justify a zero.
    for f in sorted((folder/'generation_attempts'/name).glob('????/????.json')):
        packet = read_json(f)
        response = packet.get('response') or {}
        why = invalid_response(response)
        # An early campaign client recovered one empty stop on the same
        # turn. Respect a documented, successful retry of the identical request.
        if why == 'empty_answer' and recovered_on_same_turn(f, packet):
            continue
        if why and response.get('model') == model and packet['request']['model'] == model:
            return dict(reason=why, receipt=str(f.relative_to(folder)), sha256=digest(packet))
    return None


async def generate_case(b, task, folder, a):
    if b == 'draco':
        await runner.generate(folder, [task], config(b, a), os.environ[a.api_key_env],
                              workers=1, timeout=a.timeout, search_key=os.environ[a.search_api_key_env])
    else:
        await rr.generate(a, folder, [task])


async def one(args, root, case):
    b = args.benchmark
    base = settings(args)
    cid, name = identity(b, case, base.model)
    target = root/'answers'/f'{name}.json'
    archive = root/'reruns'/name
    if target.is_file():
        row = read_json(target)
        if row.get('retry_policy'):
            freeze(archive/'decision.json', dict(row['retry_policy'], selected_sha256=digest(row)))
        verify_decision(root, name, row)
        if row['case_id'] != cid or row['text_sha256'] != digest(row['text']):
            raise ValueError('Answer integrity check failed')
        return
    failures = []
    for attempt in (1, 2, 3):
        a = settings(args, cid, attempt)
        # Separate session, logs and credentials from all earlier attempts.
        folder = archive/str(attempt)
        src = folder/'answers'/target.name
        evidence = invalid_receipt(folder, name, a.model)
        if not src.exists() and not evidence:
            try:
                await generate_case(b, case, folder, a)
            except RuntimeError:
                if not invalid_receipt(folder, name, a.model):
                    raise
            evidence = invalid_receipt(folder, name, a.model)
        if evidence:
            failures.append(evidence)
            continue
        row = read_json(src)
        done = read_json(folder/'research_sessions'/name/'complete.json')['response']
        choice = done['choices'][0]
        if (done['model'] != a.model or choice['finish_reason'] != 'stop' or
                invalid_response(done) or row['case_id'] != cid or not row['text'].strip() or
                row['text'].strip() != choice['message']['content'].strip() or
                digest(row['text']) != row['text_sha256'] or row.get('output_limit_reached')):
            raise ValueError('Incomplete or inconsistent final receipt')
        break
    else:
        row = dict(case_id=cid, text='', text_sha256=digest(''), policy_zero=True,
                   flags=['failed_after_three_attempts'])
        if b == 'draco':
            row.update(generator=a.model, report_id=name, generation_config_sha256=digest(config(b, a)))
        else:
            row.update(query_sha256=digest(case['prompt']), generation_sha256=digest(config(b, a)))
    if failures:
        zero = bool(row.get('policy_zero'))
        policy = dict(case_id=cid, attempts=attempt, failures=failures,
                      selected_attempt=None if zero else attempt, zero=zero)
        row['retry_policy'] = policy
        freeze(archive/'decision.json', dict(policy, selected_sha256=digest(row)))
    freeze(target, row)
    verify_decision(root, name, row)


def select_stage(b, stage, cases):
    # Run one stage per process, keeping independent receipts and cache keys.
    if stage == 'initial':
        return cases
    from draco_benchmark import research as dr
    from rr import research as rr_tools
    profile = read_json(HERE.parent/'protocols.json')['benchmarks'][b]['stages'][stage]
    for proto in (PROTOCOL, rr.PROTOCOL):
        proto.update(max_tool_calls=profile['max_tool_calls'], max_tool_calls_per_turn=profile['max_tool_calls_per_turn'])
        if profile['budget_feedback']:
            proto['budget_feedback']='system_and_last_tool_v1'
    if profile['budget_feedback']:
        prompt=(HERE/'draco/draco_benchmark/informed_system.txt').read_text().strip()
        for mod in (core, runner, dr, rr, rr_tools):
            mod.GENERATOR_SYSTEM=prompt
    ids = {r['case_sha256'] for r in read_json(HERE.parent/'evidence/research.json')[b] if stage in r}
    chosen = [c for c in cases if hashlib.sha256(identity(b,c,'S5.1')[0].encode()).hexdigest() in ids]
    if len(chosen)!=len(ids) or len(chosen)!=profile['n']:
        raise ValueError('Retest cohort mismatch')
    return chosen


async def execute(args):
    b = args.benchmark
    a = settings(args)
    cases = select_stage(b, args.stage, dataset(b, args.inputs))
    print(b, len(cases), 'questions', a.model, a.reasoning_effort)
    if args.phase == 'prepare':
        return
    root = args.output/args.stage/b/args.model
    root.mkdir(parents=True, exist_ok=True)
    with (root/'run.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        frozen = dict(config(b, a), system_sha256=digest(core.GENERATOR_SYSTEM))
        freeze(root/'profile.json', dict(config=frozen, dataset=digest(cases),
                                         third_attempt_policy=digest(EXCEPTIONS)))
        if b == 'draco':
            freeze(root/'generation_configs'/f'{digest(a.model)[:16]}.json', frozen)
        if args.phase == 'generate':
            if (root/'judgments').exists():
                raise ValueError('Judging already started. Use a different output directory for a new run.')
            for var in (a.api_key_env, a.search_api_key_env):
                if not os.environ.get(var):
                    raise ValueError('Missing environment variable ' + var)
            jobs = [(identity(b,c,a.model)[0], lambda c=c: one(args,root,c)) for c in cases]
            await runner.run_jobs(jobs, a.workers, root/'status.json')
            return
        ids = {identity(b, c, a.model)[1] for c in cases}
        if {p.stem for p in (root/'answers').glob('*.json')} != ids:
            raise ValueError('Resolve incomplete generations before judging')
        for name in ids:
            verify_decision(root, name, read_json(root/'answers'/f'{name}.json'))
        online = args.phase == 'judge'
        if b == 'draco':
            if online:
                await runner.judge(root, cases, JUDGE, LABEL, os.environ['MARITACA_API_KEY'],
                                   workers=args.judge_workers, timeout=a.timeout)
            result = core.summarize(root, cases, LABEL)
            if not result['complete'] or result['n_judgments'] != sum(len(core.criteria(c)) for c in cases):
                raise ValueError('Incomplete DRACO judgments')
            print('DRACO', result['by_generator'][a.model]['mean_score'])
        else:
            await rr.judge_and_score(a, root, cases, rr.DEFAULT_JUDGE, online)


def main():
    os.umask(0o077)
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('benchmark', choices=('draco','researchrubrics'))
    p.add_argument('phase', choices=('prepare','generate','judge','score'))
    p.add_argument('--stage', choices=('initial','retest','informed'), default='initial')
    p.add_argument('--model', choices=tuple(MODELS), default='s51')
    p.add_argument('--inputs', type=Path, default=HERE.parent/'.cache')
    p.add_argument('--output', type=Path, default=HERE.parent/'runs')
    p.add_argument('--workers', type=int, default=12)
    p.add_argument('--judge-workers', type=int, default=16)
    args = p.parse_args()
    if args.stage != "initial" and args.model != "s51":
        p.error("Retest cohorts apply only to S5.1")
    if min(args.workers, args.judge_workers) < 1:
        p.error('Worker counts must be positive')
    args.inputs = args.inputs.resolve()
    args.output = args.output.resolve()
    if args.phase == 'score':
        if args.benchmark == 'draco' and not (args.inputs/'draco/test.jsonl').is_file():
            p.error('Run prepare first')
        if args.benchmark == 'researchrubrics':
            required = read_json(HERE/'rr/upstream_manifest.json')['sources']
            if not all((args.inputs/'researchrubrics'/f).is_file() for f in required):
                p.error('Run prepare first')
    asyncio.run(execute(args))


if __name__ == '__main__':
    main()
