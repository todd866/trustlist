#!/usr/bin/env bash
# Run the same verification as the optional hosted workflow.
set -euo pipefail
cd "$(dirname "$0")/.."

# The signature tests otherwise skip when OpenSSH is absent.
command -v ssh-keygen >/dev/null
python3 -m py_compile bin/trustlist test/run.py
bash -n examples/make.sh
python3 test/run.py
