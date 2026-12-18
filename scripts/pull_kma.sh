#!/usr/bin/env bash
# Every KMA API Hub pull, in order, with a retry loop. Cached and resumable: rerun after any stop.
# The key comes from KMA_APIHUB_KEY, or from ~/.secrets by eval of its one export line; it is
# never printed. Exit 75 from pull/kma.py means today's call budget (19,000) is spent:
# wait for the next KST day. Any other failure retries in 10 minutes.
set -uo pipefail
cd "$(dirname "$0")/.."
if [ -z "${KMA_APIHUB_KEY:-}" ] && [ -f ~/.secrets ]; then eval "$(grep -E '^export KMA_APIHUB_KEY=' ~/.secrets)"; fi
until uv run python pull/kma.py all; do
  rc=$?
  if [ "$rc" -eq 75 ]; then
    now=$(TZ=Asia/Seoul date +%s); next=$(TZ=Asia/Seoul date -d 'tomorrow 00:05' +%s)
    echo "budget spent, sleeping $(( (next - now) / 60 )) min"; sleep $(( next - now ))
  else
    echo "retry in 10 min (exit $rc)"; sleep 600
  fi
done
echo "kma pulls done"
