K=/nix/store/rwh2qgaydq0926df7jhkx92fcha1ywbs-basalt-inkling2-kivi-tests-0.5.7
PY=/nix/store/df7svziz5wd7ivzg1rn0zb3rka09w4j9-python3-3.14.10-env/bin/python
cd $K && $PY -m serve.server --mock-engine --host 127.0.0.1 --port 18098 > /tmp/mockm.log 2>&1 &
S=$!
for i in $(seq 1 30); do $PY -c "import urllib.request as u; u.urlopen('http://127.0.0.1:18098/health', timeout=2)" 2>/dev/null && break; sleep 1; done
$PY -c "import urllib.request as u, json; print(json.dumps(json.load(u.urlopen('http://127.0.0.1:18098/v1/models')), indent=1)[:1500])"
kill $S
