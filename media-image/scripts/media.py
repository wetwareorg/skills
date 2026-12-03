#!/usr/bin/env python3
"""Generate an image or video with Higgsfield through the wetwareorg/skills `media` workflow.

  media.py image "<prompt>" [--aspect-ratio 1:1] [--resolution 720p|1080p] [--batch 1|4]
  media.py video "<prompt>" [--image-url URL] [--duration 4-15] [--aspect-ratio 16:9]
                            [--resolution 480p|720p|1080p|4k] [--no-audio]
  common: [--endpoint ID] [--args JSON] [--save DIR] [--no-save] [--timeout SECONDS]

The Higgsfield key never leaves GitHub: this script only needs GH_TOKEN (or GITHUB_TOKEN)
with `repo` + `workflow` scope on MEDIA_REPO (default wetwareorg/skills). It prints the
result JSON, then the absolute path of each saved file, one per line.
"""
import io
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
import zipfile

API = "https://api.github.com"
REPO = os.environ.get("MEDIA_REPO", "wetwareorg/skills")
DEFAULTS = {
    "image": "higgsfield-ai/soul/standard",
    "video": "bytedance/seedance-2.0/text-to-video",
    "video+image": "bytedance/seedance-2.0/image-to-video",
}


def token():
    t = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not t:
        sys.exit("GH_TOKEN (or GITHUB_TOKEN) is not set")
    return t


def gh(method, path, body=None, raw=False):
    req = urllib.request.Request(API + path, method=method, data=json.dumps(body).encode() if body is not None else None)
    req.add_unredirected_header("Authorization", f"Bearer {token()}")
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("User-Agent", "wetware-media/1")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            data = r.read()
    except urllib.error.HTTPError as e:
        sys.exit(f"GitHub {method} {path} -> {e.code}: {e.read().decode(errors='replace')[:300]}")
    return data if raw else (json.loads(data) if data else {})


def parse(argv):
    if len(argv) < 2 or argv[0] not in ("image", "video"):
        sys.exit(__doc__)
    kind, prompt, rest = argv[0], argv[1], argv[2:]
    o = {"save": os.path.expanduser("~/.hermes/cache/media") if os.path.isdir(os.path.expanduser("~/.hermes")) else os.getcwd()}
    i = 0
    while i < len(rest):
        a = rest[i]
        if a in ("--no-audio", "--no-save"):
            o[a[2:]] = True
            i += 1
        else:
            if i + 1 >= len(rest):
                sys.exit(f"{a} needs a value")
            o[a.lstrip("-").replace("-", "_")] = rest[i + 1]
            i += 2
    body = {"prompt": prompt} if prompt else {}
    if kind == "image":
        body.update(aspect_ratio=o.get("aspect_ratio", "1:1"), resolution=o.get("resolution", "720p"),
                    batch_size=int(o.get("batch", 1)))
        endpoint = DEFAULTS["image"]
    else:
        body.update(duration=int(o.get("duration", 5)), resolution=o.get("resolution", "720p"),
                    generate_audio=not o.get("no-audio"))
        if o.get("image_url"):
            body["image_url"] = o["image_url"]
            endpoint = DEFAULTS["video+image"]
        else:
            body["aspect_ratio"] = o.get("aspect_ratio", "16:9")
            endpoint = DEFAULTS["video"]
    if o.get("args"):
        body = json.loads(o["args"])
    return o.get("endpoint", endpoint), body, o


def main(argv):
    endpoint, body, o = parse(argv)
    tag = uuid.uuid4().hex
    timeout = int(o.get("timeout", 1200))
    gh("POST", f"/repos/{REPO}/actions/workflows/media.yml/dispatches",
       {"ref": "main", "inputs": {"endpoint": endpoint, "args": json.dumps(body), "tag": tag, "timeout": str(timeout)}})
    print(f"dispatched {endpoint} (tag {tag})", file=sys.stderr)
    run, deadline = None, time.time() + timeout + 600
    while time.time() < deadline:
        time.sleep(5)
        if run is None:
            runs = gh("GET", f"/repos/{REPO}/actions/workflows/media.yml/runs?event=workflow_dispatch&per_page=30")
            run = next((r for r in runs.get("workflow_runs", []) if r.get("display_title") == f"media {tag}"), None)
            if run:
                print(f"run {run['html_url']}", file=sys.stderr)
            continue
        run = gh("GET", f"/repos/{REPO}/actions/runs/{run['id']}")
        if run["status"] == "completed":
            break
    else:
        sys.exit(f"gave up waiting for the run (tag {tag})")
    arts = gh("GET", f"/repos/{REPO}/actions/runs/{run['id']}/artifacts").get("artifacts", [])
    art = next((a for a in arts if a["name"] == "result"), None)
    if not art:
        sys.exit(f"run ended {run['conclusion']} without a result: {run['html_url']}")
    with zipfile.ZipFile(io.BytesIO(gh("GET", f"/repos/{REPO}/actions/artifacts/{art['id']}/zip", raw=True))) as z:
        result = json.loads(z.read("result.json"))
    result["run"] = run["html_url"]
    print(json.dumps(result, indent=2))
    if result.get("status") != "completed":
        return 1
    if not o.get("no-save"):
        os.makedirs(o["save"], exist_ok=True)
        for n, url in enumerate(result["urls"]):
            ext = os.path.splitext(urllib.parse.urlparse(url).path)[1] or ".bin"
            path = os.path.abspath(os.path.join(o["save"], f"{result['request_id']}-{n}{ext}"))
            req = urllib.request.Request(url, headers={"User-Agent": "wetware-media/1"})
            with urllib.request.urlopen(req, timeout=300) as r, open(path, "wb") as f:
                f.write(r.read())
            print(path)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
