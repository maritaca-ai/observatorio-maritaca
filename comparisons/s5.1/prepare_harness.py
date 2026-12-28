"""Export the nine pinned Portuguese harnesses from a local Observatory Git clone."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parent


def prepare(repo, dest):
    def git(*args):
        return subprocess.check_output(['git', '-C', str(repo), *args])

    config = json.loads((ROOT/'protocols.json').read_text(encoding='utf-8'))
    rev = config['observatory_revision']
    paths = ['src', 'scripts', 'profiles', 'locks', 'envs', 'pyproject.toml', 'README.md']
    recipes = {}
    for key, item in config['benchmarks'].items():
        if 'path' not in item:
            continue
        path = item['path']
        if git('rev-parse', rev + ':' + path).decode().strip() != item['git_tree']:
            raise ValueError(f'Different harness for {key}')
        paths.append(path)
        profile = config['checkpoint']
        recipes[key] = {
            'context_length': item['context'],
            'request_defaults': {**profile['sampling'], 'temperature': item['temperature'],
                                 'max_tokens': item['max_tokens'],
                                 'chat_template_kwargs': profile['chat_template_kwargs']},
            'source': path, 'judge': item.get('judge')
        }
    blue = git('show', config['bluex_revision'] + ':' + config['bluex_file'])
    if hashlib.sha256(blue).hexdigest() != config['bluex_sha256']:
        raise ValueError('Unexpected BLUEX revision')
    entries = git('ls-tree', '-r', '-z', rev, '--', *paths).split(b'\0')
    dest.mkdir(exist_ok=False, parents=True)
    for line in entries:
        if not line:
            continue
        meta, rel = line.decode().split('\t', 1)
        mode, kind, oid = meta.split()
        path = dest/rel
        if kind != 'blob' or mode not in ('100644', '100755') or not path.resolve().is_relative_to(dest.resolve()):
            raise ValueError('Unexpected source path or mode')
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_bytes(git('cat-file', 'blob', oid))
        if mode == '100755':
            path.chmod(0o755)
    (dest/config['bluex_file']).write_bytes(blue)
    (dest/'s51-profiles.json').write_text(
        json.dumps(recipes, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    for row in recipes.values():
        for target in ('fork', 'upstream.lock.json', 'protocol.json'):
            if not (dest/row['source']/target).exists():
                raise FileNotFoundError(row['source'] + '/' + target)
    print(f'{len(recipes)} harnesses from {rev} + BLUEX criterion-ids-v2')
    print(dest/'s51-profiles.json')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', type=Path, default=ROOT.parents[1], help='Full Git clone with both pinned commits')
    parser.add_argument('--dest', type=Path, default=ROOT/'.cache'/'observatory', help='New directory to create')
    args = parser.parse_args()
    prepare(args.repo, args.dest)
