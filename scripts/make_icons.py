"""Generate the picture icons for the web page with FAL nano-banana-pro (no real brand logos).

    ~/.local/run_ipv4.sh python scripts/make_icons.py name="what to draw" ...

Writes web/img/<name>.jpg (small JPEGs). Needs FAL_KEY_B64.
"""
import base64
import io
import json
import os
import sys
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STYLE = ("A single app-icon style picture on a plain deep charcoal background, soft studio light, rounded square "
         "composition, glossy 3D clay look, one object only, centered, no text, no letters, no logo, no brand: ")


def gen(prompt):
    key = base64.b64decode(os.environ["FAL_KEY_B64"]).decode().strip()
    body = json.dumps({"prompt": STYLE + prompt, "num_images": 1, "aspect_ratio": "1:1"}).encode()
    wait = 3
    for attempt in range(6):
        try:
            req = urllib.request.Request("https://fal.run/fal-ai/nano-banana-pro", data=body, method="POST",
                                         headers={"Authorization": f"Key {key}", "Content-Type": "application/json"})
            out = json.load(urllib.request.urlopen(req, timeout=240))
            return urllib.request.urlopen(out["images"][0]["url"], timeout=120).read()
        except Exception as e:
            if attempt == 5:
                raise RuntimeError(f"FAL failed ({type(e).__name__})") from None
            time.sleep(wait)
            wait *= 2


def save(name, data, size=256):
    from PIL import Image

    im = Image.open(io.BytesIO(data)).convert("RGB").resize((size, size), Image.LANCZOS)
    im.save(os.path.join(ROOT, "web", "img", f"{name}.jpg"), quality=84)


if __name__ == "__main__":
    for arg in sys.argv[1:]:
        name, prompt = arg.split("=", 1)
        save(name, gen(prompt))
        print("made", name, flush=True)
