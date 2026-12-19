#!/usr/bin/env sh
# One-step install or update of the AI Rules & Skills pack. See scripts/install.py.
#   sh .agents/install.sh                          (inside a project that has .agents/)
#   sh /path/to/pack/.agents/install.sh <project>  (copy the pack in, then install)
exec sh "$(dirname "$0")/scripts/run-python.sh" install.py "$@"
