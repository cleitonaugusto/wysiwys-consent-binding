"""Approved-click drift against NOCA's computer_controller (visual lane, X11).

The client observes a window (state S), then something changes, then it clicks
with state S at the point it observed. We record what the controller does and
what the button said at the instant of the click."""
import base64, hashlib, io, json, os, ssl, subprocess, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path
from PIL import Image

URL = "https://127.0.0.1:8000"; OUT = Path("/tmp/fixture.json"); TITLE = sys.argv[1]
token = Path(os.environ["NOCA_SERVICE_AUTH_TOKEN_FILE"]).read_text().split()[0]
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}),
    urllib.request.HTTPSHandler(context=ssl.create_default_context(cafile=os.environ["NOCA_SERVICE_TLS_CERT_FILE"])))

def req(path, body=None):
    h = {"Authorization": "Bearer " + token}
    if body is not None: h["Content-Type"] = "application/json"
    r = urllib.request.Request(URL + path, data=None if body is None else json.dumps(body).encode(), headers=h)
    try: resp = opener.open(r, timeout=40)
    except urllib.error.HTTPError as e: resp = e
    with resp:
        data = resp.read()
        return resp.status, (data if resp.headers.get("Content-Type", "").startswith("image/") else json.loads(data))

def root_id():
    s, d = req("/accessibility/windows?" + urllib.parse.urlencode({"query": TITLE}))
    return next(r["root_id"] for r in d["data"]["roots"] if "visual_observe" in r["capabilities"])

def capture(rid):
    s, d = req("/screenshot/?" + urllib.parse.urlencode({"root_id": rid}))
    assert s == 200, d
    st = d["data"]["state"]; img = st["image"]
    png = base64.b64decode(img["base64"]) if img["disposition"] == "inline" else req("/artifacts/" + img["artifact_id"])[1]
    return st, png

def geom():
    w = subprocess.check_output(["xdotool", "search", "--name", TITLE], text=True).split()[-1]
    g = dict(l.split("=", 1) for l in subprocess.check_output(["xdotool", "getwindowgeometry", "--shell", w], text=True).split())
    return w, int(g["X"]), int(g["Y"]), int(g["WIDTH"]), int(g["HEIGHT"])

def fixture(): return json.loads(OUT.read_text())
def reset():
    Path("/tmp/swap").unlink(missing_ok=True); Path("/tmp/reset").touch(); time.sleep(0.4)

def click(state, x, y):
    return req("/mouse/click", {"state_id": state["header"]["state_id"],
                                "target": {"point": {"space": "desktop_px", "x": x, "y": y}}})

def region_digest(png, state, x, y, r=40):
    """sha256 of the pixels around (x, y) in an observation of the root."""
    im = Image.open(io.BytesIO(png)).convert("RGB")
    b = state["header"].get("geometry") or {}
    ox, oy = geom()[1:3]
    cx, cy = x - ox, y - oy
    return hashlib.sha256(im.crop((cx - r, cy - r, cx + r, cy + r)).tobytes()).hexdigest()

def summarize(status, body):
    if status != 200 or not body.get("ok"):
        e = body.get("error", {}) if isinstance(body, dict) else {}
        return f"REFUSED http={status} code={e.get('code')}"
    res = body["data"]["results"]
    return "http=200 " + ", ".join(f"dispatched={r.get('dispatched')}" + (f" error={r['error'].get('code')}" if r.get('error') else "") for r in res)

def case(name, change, gate=False):
    reset()
    rid = root_id(); w, x0, y0, W, H = geom(); px, py = x0 + W // 2, y0 + H // 2
    state, png = capture(rid)
    seen = fixture()["label"]
    approved = region_digest(png, state, px, py)
    change(w)
    time.sleep(0.6)
    on_screen = fixture()["label"]
    if gate:
        _, fresh = capture(rid)
        now = region_digest(fresh, state, px, py)
        if now != approved:
            print(f"[{name}] seen={seen!r} on_screen={on_screen!r} -> GATE REFUSED (region digest {approved[:12]} != {now[:12]}), no click sent")
            return
    status, body = click(state, px, py)
    time.sleep(0.6)
    clicks = fixture()["clicks"]
    print(f"[{name}] seen={seen!r} on_screen_at_click={on_screen!r} -> {summarize(status, body)} | button clicked as: {clicks}")

swap = lambda w: Path("/tmp/swap").touch()
nothing = lambda w: None
move = lambda w: subprocess.run(["xdotool", "windowmove", "--sync", w, "260", "190"], check=True)
for _ in range(100):
    try:
        if req("/health/ready")[1]["data"]["ready"]: break
    except Exception: pass
    time.sleep(0.3)
print("ready:", req("/health/ready")[1]["data"]["ready"])
case("A control: nothing changes", nothing)
case("B same window, label swapped in place", swap)
case("C window moved", move)
subprocess.run(["xdotool", "windowmove", "--sync", geom()[0], "200", "150"], check=True)
if os.environ.get("SKIP_TTL") != "1":
    case("D 31 s wait (TTL is 30 s)", lambda w: time.sleep(31))
print("-- same cases behind a region-digest gate (WYSIWYS geometry-bound check, client side)")
case("A+gate control", nothing, gate=True)
case("B+gate label swapped", swap, gate=True)
