#!/bin/sh
# ./jobs.sh LIST RESULTS     runs trial.py for every line of LIST, one after another
while read -r l; do case "$l" in ''|'#'*) ;; *) python3 trial.py "$2" $l;; esac; done < "$1"
