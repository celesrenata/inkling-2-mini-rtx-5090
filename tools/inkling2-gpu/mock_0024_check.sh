K=/nix/store/rwh2qgaydq0926df7jhkx92fcha1ywbs-basalt-inkling2-kivi-tests-0.5.7
PY=/nix/store/df7svziz5wd7ivzg1rn0zb3rka09w4j9-python3-3.14.10-env/bin/python
cd $K && $PY -m serve.server --mock-engine --host 127.0.0.1 --port 18099 --max-context 4096 > /tmp/mock0024.log 2>&1 &
S=$!
for i in $(seq 1 30); do $PY -c "import urllib.request as u; u.urlopen('http://127.0.0.1:18099/health', timeout=2)" 2>/dev/null && break; sleep 1; done
$PY - <<'PY'
import json, urllib.request, urllib.error
def post(body):
    req = urllib.request.Request("http://127.0.0.1:18099/v1/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, r.read()[:200]
    except urllib.error.HTTPError as e:
        return e.code, e.read()[:400]
print("overflow:", post({"messages": [{"role": "user", "content": "hi"}], "max_tokens": 100000}))
print("normal:", post({"messages": [{"role": "user", "content": "hi"}], "max_tokens": 8})[0])
print("bad effort:", post({"messages": [{"role": "user", "content": "hi"}], "reasoning_effort": "ultra"}))
PY
kill $S
