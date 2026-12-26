#!/bin/sh
# Runs the lines of a list one after another:  S=folder_for_photos ./jobs.sh LIST.jobs OUT.jsonl
cd "$(dirname "$0")"
while read -r l; do
  case "$l" in ''|'#'*) continue;; esac
  python3 trial.py "$2" $l
done < "$1"
