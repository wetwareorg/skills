#!/usr/bin/env python3
"""Higgsfield REST client for the media workflow. Stdlib only.

  hf.py check
  hf.py run <endpoint> <args-json> [--key IDEMPOTENCY_KEY] [--timeout SECONDS] [--out result.json]

The API key is read from HIGGSFIELD_API_KEY (complete copied credential, `id:secret`).
"""
import json
import os
import random
import sys
import time
import urllib.error
import urllib.request
import uuid

BASE = "https://api.higgsfield.ai"
TERMINAL = {"completed", "failed", "nsfw", "canceled"}


def key():
    k = os.environ.get("HIGGSFIELD_API_KEY", "").strip()
    if not k:
        sys.exit("HIGGSFIELD_API_KEY is not set")
    return k


def call(method, path, body=None, headers=None):
    h = {"Authorization": f"Key {key()}", "Accept": "application/json", "User-Agent": "wetware-media/1"}
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        h["Content-Type"] = "application/json"
    h.update(headers or {})
    req = urllib.request.Request(BASE + path, data=data, headers=h, method=method)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            raw = r.read()
            return r.status, json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            return e.code, json.loads(raw)
        except ValueError:
            return e.code, {"detail": raw.decode(errors="replace")[:500]}


def check():
    code, body = call("GET", f"/requests/{uuid.uuid4()}/status")
    if code == 401:
        sys.exit(f"key rejected (401): {body.get('detail')}")
    if code not in (404, 200):
        sys.exit(f"unexpected {code}: {body}")
    print(f"key ok ({code} on an unknown request id)")


def media_urls(result):
    urls = [i["url"] for i in result.get("images") or [] if i.get("url")]
    for k in ("video", "audio"):
        if isinstance(result.get(k), dict) and result[k].get("url"):
            urls.append(result[k]["url"])
    return urls


def submit(endpoint, args, idem):
    for attempt in range(4):
        try:
            code, body = call("POST", "/" + endpoint.strip("/"), args, {"Idempotency-Key": idem})
        except (urllib.error.URLError, TimeoutError) as e:
            code, body = 0, {"detail": str(e)}
        if code in (200, 201, 202) and body.get("request_id"):
            return body
        if code and code < 500 and code != 429:
            sys.exit(f"submit rejected ({code}): {json.dumps(body)[:800]}")
        time.sleep(2 ** attempt + random.random())
    sys.exit(f"submit failed after retries ({code}): {json.dumps(body)[:800]}")


def run(endpoint, args, idem, timeout, out):
    sub = submit(endpoint, args, idem)
    rid = sub["request_id"]
    print(f"request_id {rid}")
    deadline, delay, result = time.time() + timeout, 2.0, {"status": sub.get("status")}
    while time.time() < deadline:
        try:
            code, body = call("GET", f"/requests/{rid}/status")
        except (urllib.error.URLError, TimeoutError):
            code, body = 0, {}
        if code == 200:
            result = body
            if body.get("status") in TERMINAL:
                break
        elif code in (401, 404):
            sys.exit(f"status {code}: {body}")
        print(f"  {result.get('status')}")
        time.sleep(delay + random.uniform(0, 0.5))
        delay = min(delay * 1.5, 10.0)
    else:
        code, _ = call("POST", f"/requests/{rid}/cancel")
        result["status"] = "canceled" if code == 202 else "timeout"
        print(f"timed out after {timeout}s; cancel returned {code}")
    record = {
        "endpoint": endpoint,
        "request_id": rid,
        "status": result.get("status"),
        "urls": media_urls(result),
        "expires_at": result.get("expires_at"),
        "error": result.get("error"),
    }
    with open(out, "w") as f:
        json.dump(record, f, indent=2)
    print(json.dumps(record, indent=2))
    return 0 if record["status"] == "completed" else 1


def main(argv):
    if argv[:1] == ["check"]:
        return check()
    if len(argv) >= 3 and argv[0] == "run":
        opts = dict(zip(argv[3::2], argv[4::2]))
        args = json.loads(argv[2])
        if not isinstance(args, dict):
            sys.exit("args must be a JSON object")
        return run(argv[1], args, opts.get("--key") or str(uuid.uuid4()),
                   int(opts.get("--timeout", 1200)), opts.get("--out", "result.json"))
    sys.exit(__doc__)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
