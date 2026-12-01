"""Download the art in pins.json into art/ and the video clips into videos/ (run in GitHub Actions)."""
import json, os, shutil, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
data = json.load(open(os.path.join(ROOT, "pins.json"), encoding="utf-8"))
os.makedirs(os.path.join(ROOT, "art"), exist_ok=True)
for key, url in data["art"].items():
    if not url.startswith("http"):
        # repo-local still (e.g. a frame from one of the videos)
        shutil.copyfile(os.path.join(ROOT, url), os.path.join(ROOT, "art", key + ".jpg"))
        print("copied", key, "from", url)
        continue
    req = urllib.request.Request(url, headers={"User-Agent": "pin-builder"})
    with urllib.request.urlopen(req, timeout=60) as r:
        body = r.read()
    with open(os.path.join(ROOT, "art", key + ".jpg"), "wb") as f:
        f.write(body)
    print("fetched", key, len(body), "bytes")

os.makedirs(os.path.join(ROOT, "videos"), exist_ok=True)
for key, url in data.get("videos", {}).items():
    dest = os.path.join(ROOT, "videos", key + ".mp4")
    if os.path.exists(dest):
        continue
    req = urllib.request.Request(url, headers={"User-Agent": "pin-builder"})
    with urllib.request.urlopen(req, timeout=120) as r:
        body = r.read()
    with open(dest, "wb") as f:
        f.write(body)
    print("fetched video", key, len(body), "bytes")
