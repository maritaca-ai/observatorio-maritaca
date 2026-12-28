#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../../.cache"
test ! -e fixture
uv pip install --python-version 3.9 --target fixture httpbin==0.7.0 Flask==2.0.3 werkzeug==2.0.3 flasgger==0.9.7.1 Jinja2==3.1.6 itsdangerous==2.2.0 decorator==5.1.1
tar czf fixture.tar.gz fixture
