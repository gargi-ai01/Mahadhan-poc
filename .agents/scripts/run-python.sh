#!/usr/bin/env sh
# Run a sibling Python script with the first working Python 3.9+ interpreter.
# Each candidate is actually executed, not just looked up: on Windows,
# `python3` is often a Microsoft Store stub that exists on PATH but fails.
set -e
script="$(dirname "$0")/$1"
shift
for py in python3 python py; do
  if "$py" -c 'import sys; sys.exit(sys.version_info < (3, 9))' >/dev/null 2>&1; then
    exec "$py" "$script" "$@"
  fi
done
echo "error: no working Python 3.9+ found (tried python3, python, py)" >&2
exit 127
