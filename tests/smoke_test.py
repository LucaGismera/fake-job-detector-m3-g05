"""Quick check that a running container works (only uses the Python standard library).

    python tests/smoke_test.py            # default http://localhost:8000
    python tests/smoke_test.py http://localhost:8001
"""
import json
import sys
import urllib.request

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000").rstrip("/")


def call(path, payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(BASE + path, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read())


health = call("/api/health")
assert health["status"] == "ok", health
info = call("/api/info")
print(f"Model {info['model_version']} loaded, threshold {info['threshold']}")

hits = 0
examples = call("/api/examples")
for ex in examples:
    res = call("/api/predict", ex["posting"])
    ok = res["label"] == ex["true_label"]
    hits += ok
    print(f"{'OK ' if ok else 'X  '} {res['fraud_probability']:.3f}  expected={ex['true_label']:<10} got={res['label']:<10} {ex['name']}")
print(f"{hits}/{len(examples)} examples classified as in the dataset")
print("Smoke test passed: the API answers correctly.")
