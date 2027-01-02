#!/usr/bin/env bash
# CI: run one check. When it fails, its failure lines are repeated as annotations of the job: the log of a job
# can be read only after signing in, the annotations by anyone (the local session has no sign-in).
#     bash tools/ci_check.sh python -m easytext_build.addon_check
export PYTHONUNBUFFERED=1 # a traceback (stderr) then stands after the lines printed before it
log="$(mktemp)"
"$@" 2>&1 | tee "$log"
code=${PIPESTATUS[0]}
if [ "$code" -ne 0 ]; then
  if grep -q "FAILED:" "$log"; then sed -n "/FAILED:/,\$p" "$log" | head -n 9
  elif grep -q "^Traceback" "$log"; then awk '/^Traceback/ { n = 0; on = 1 } on { line[n++] = $0; if ($0 !~ /^(Traceback| )/) on = 0 } END { for (i = 0; i < n; i++) print line[i] }' "$log" | tail -n 9
  else tail -n 9 "$log"; fi |
    while IFS= read -r line; do echo "::error::${line:0:900}"; done
fi
exit "$code"
