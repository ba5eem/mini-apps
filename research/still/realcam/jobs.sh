#!/bin/sh
# ./jobs.sh LIST PROGRAMS   runs trial.py once for every line of LIST (its arguments), PROGRAMS at a time.  A line starting with # is left out.
cd "$(dirname "$0")"
grep -v '^#' "$1" | grep . | xargs -P "$2" -d '\n' -I{} sh -c 'python3 trial.py {}'
