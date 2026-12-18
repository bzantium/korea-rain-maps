"""Generate a photographic background plate for the cover with Vertex AI Gemini image models.

The plate carries no meaning: every gauge, cell and colour that says something is drawn in code
on top of it (analysis/cover_v3.py). Each call is logged with its estimated cost to
logs/cover_plates.tsv.

    uv run python analysis/cover_plate.py NAME "prompt" [model] [guide.png]
"""
import base64
import datetime
import json
import os
import subprocess
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJECT = os.environ["GOOGLE_CLOUD_PROJECT"]   # a project with Vertex AI enabled
PRICE = {"gemini-3.1-flash-image": 0.067, "gemini-3-pro-image": 0.134,
         "gemini-2.5-flash-image": 0.039}   # USD per output image (2K where supported), list price


def main(name, prompt, model="gemini-3.1-flash-image", guide=None):
    tok = subprocess.check_output(["gcloud", "auth", "print-access-token"], text=True).strip()
    url = (f"https://aiplatform.googleapis.com/v1/projects/{PROJECT}/locations/global/publishers/google/"
           f"models/{model}:generateContent")
    img_cfg = {"aspectRatio": "16:9"}
    if "2.5" not in model:
        img_cfg["imageSize"] = "2K"
    parts = [{"text": prompt}]
    if guide:   # a layout image (real river and roads) for the model to follow
        parts.insert(0, {"inlineData": {"mimeType": "image/png",
                                        "data": base64.b64encode(open(guide, "rb").read()).decode()}})
    body = {"contents": [{"role": "user", "parts": parts}],
            "generationConfig": {"responseModalities": ["IMAGE"], "imageConfig": img_cfg}}
    req = urllib.request.Request(url, json.dumps(body).encode(), {"Authorization": f"Bearer {tok}",
                                                                  "Content-Type": "application/json"})
    try:
        out = json.load(urllib.request.urlopen(req, timeout=300))
    except urllib.error.HTTPError as e:
        print(e.code, e.read()[:800].decode())
        sys.exit(1)
    n = 0
    path = None
    for c in out.get("candidates", []):
        for p in c.get("content", {}).get("parts", []):
            if "inlineData" in p:
                path = os.path.join(ROOT, ".cache", "plates", f"{name}.png")
                open(path, "wb").write(base64.b64decode(p["inlineData"]["data"]))
                n += 1
    cost = PRICE.get(model, 0.07) * max(n, 1)
    log = os.path.join(ROOT, "logs", "cover_plates.tsv")
    new = not os.path.exists(log)
    with open(log, "a") as f:
        if new:
            f.write("time\tname\tmodel\timages\tusd_est\tusage\tprompt\n")
        f.write(f"{datetime.datetime.now().isoformat(timespec='seconds')}\t{name}\t{model}\t{n}\t{cost:.3f}\t"
                f"{json.dumps(out.get('usageMetadata', {}))}\t{prompt}{' [guide ' + os.path.basename(guide) + ']' if guide else ''}\n")
    print(path, n, f"usd~{cost:.3f}", out.get("usageMetadata", {}))


if __name__ == "__main__":
    main(*sys.argv[1:])
