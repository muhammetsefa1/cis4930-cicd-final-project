"""Verify real HTTP behavior, service communication, and persistent storage."""
import json
import os
import subprocess
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

BASE = os.environ.get("APP_URL", "http://127.0.0.1:8080")


def request(path, method="GET"):
    req = urllib.request.Request(BASE + path, method=method)
    with urllib.request.urlopen(req, timeout=4) as response:
        return response.status, response.read().decode()


def wait_for(path):
    for _ in range(60):
        try:
            status, body = request(path)
            if status == 200:
                return json.loads(body)
        except (OSError, urllib.error.URLError):
            pass
        time.sleep(2)
    raise AssertionError(f"Service did not become ready: {path}")


frontend = wait_for("/health")
backend = wait_for("/api/health")
assert frontend["role"] == "frontend" and frontend["status"] == "ok"
assert backend["role"] == "backend" and backend["status"] == "ok"
assert frontend["version"] == backend["version"]
expected = os.environ.get("EXPECTED_VERSION")
if expected:
    assert frontend["version"] == expected, "The deployed image does not match this commit"
status, homepage = request("/")
assert status == 200 and "Cloud Pipeline Lab" in homepage
before = json.loads(request("/api/counter")[1])["count"]
increment = json.loads(request("/api/counter", "POST")[1])
assert increment["count"] == before + 1
assert json.loads(request("/api/counter")[1])["count"] == before + 1
try:
    request("/missing-route")
    raise AssertionError("Unknown routes must return HTTP 404")
except urllib.error.HTTPError as error:
    assert error.code == 404
print("PASS: frontend HTTP 200 and backend reachable through the Docker network", flush=True)
print(f"PASS: counter changed from {before} to {before + 1}", flush=True)
subprocess.run(["docker", "restart", "cis4930-pipeline-backend"], check=True)
wait_for("/api/health")
after = json.loads(request("/api/counter")[1])["count"]
assert after == before + 1, "Counter was lost during the backend restart"
print(f"PASS: counter remains {after} after backend restart (persistent volume)", flush=True)
print(f"PASS: deployed revision {frontend['version']}", flush=True)
report = {"result": "PASS", "verified_at": datetime.now(timezone.utc).isoformat(), "application_url": BASE, "frontend": frontend, "backend": backend, "counter_before": before, "counter_after_increment": before + 1, "counter_after_restart": after, "checks": ["frontend_http_200", "backend_service_communication", "matching_deployed_revision", "counter_increment", "http_404", "volume_persists_after_restart"]}
Path("evidence").mkdir(exist_ok=True)
Path("evidence/verification.json").write_text(json.dumps(report, indent=2) + "\n")
