#!/usr/bin/env bash
# CI: run one check. When it fails, its failure lines are repeated as annotations of the job: the log of a job
# can be read only after signing in, the annotations by anyone (the local session has no sign-in).
#     bash tools/ci_check.sh python -m easytext_build.addon_check
log="$(mktemp)"
"$@" 2>&1 | tee "$log"
code=${PIPESTATUS[0]}
if [ "$code" -ne 0 ]; then
  if grep -q "FAILED:" "$log"; then sed -n "/FAILED:/,\$p" "$log" | head -n 9; else tail -n 9 "$log"; fi |
    while IFS= read -r line; do echo "::error::${line:0:900}"; done
fi
exit "$code"
