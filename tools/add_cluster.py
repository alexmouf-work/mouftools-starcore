"""Add (or replace) a cluster planet in the page's planet sheet and scene data, from the mod's own art.

    python3 tools/add_cluster.py <slim dir> <key> <cube_planets json> [--shell #rrggbb] [--holes 0,..]

The json and its member nets come from the mod's `scripts/art/planet_cube_layers.py planet <dim>` (the Python mirror of
CubePlanetArt, held to the game by planet_look_parity.py), written to its `scripts/visual/out/cube_planets/`. Each member net goes
into `planets.webp` at native size (x1, as the Stellate Cluster's do) and `journey.json` gets `PLANETS[key]` with the members' places,
plus what CubePlanetLook draws round them: the cluster glow's colour (`shell`) and which members are black holes (`holes`, drawn with
the hard rim). Lossless WebP in, lossless WebP out.
"""
import argparse, json, os
from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument("slim"); ap.add_argument("key"); ap.add_argument("meta")
ap.add_argument("--shell"); ap.add_argument("--holes", default="")
a = ap.parse_args()

meta = json.load(open(a.meta)); src = os.path.dirname(a.meta)
stem = os.path.basename(a.meta)[:-5]
J = json.load(open(os.path.join(a.slim, "journey.json")))
sheet = Image.open(os.path.join(a.slim, "planets.webp")).convert("RGBA")
P = J["planets"]; cells, names = P["cells"], P["names"]

def free_spot(w, h):
    """the first 512-grid slot, reading order, that no cell covers"""
    taken = [(x, y, cw * 1, ch) for x, y, cw, ch, _ in cells]
    y = 0
    while True:
        for x in range(0, sheet.width - w + 1, 512):
            if not any(x < tx + tw and tx < x + w and y < ty + th and ty < y + h for tx, ty, tw, th in taken):
                return x, y
        y += 256

for i, m in enumerate(meta["members"]):
    net = Image.open(os.path.join(src, m["file"])).convert("RGBA")
    name = f"{stem}_m{i}"
    if name in names:
        x, y = cells[names[name]][:2]
    else:
        x, y = free_spot(*net.size)
        names[name] = len(cells); cells.append([x, y, net.width, net.height, 1])
    if y + net.height > sheet.height:
        grown = Image.new("RGBA", (sheet.width, y + net.height)); grown.paste(sheet, (0, 0)); sheet = grown
    sheet.paste(net, (x, y))

entry = {"stem": stem, "glow": None,
         "members": [{"pos": m["pos"], "half": m["half"], "rot": m["rot"]} for m in meta["members"]]}
if a.shell: entry["shell"] = a.shell
if a.holes: entry["holes"] = [int(v) for v in a.holes.split(",")]
J["PLANETS"][a.key] = entry
sheet.save(os.path.join(a.slim, "planets.webp"), lossless=True, quality=100, method=6)
json.dump(J, open(os.path.join(a.slim, "journey.json"), "w"), separators=(",", ":"))
print(a.key, len(meta["members"]), "members; sheet", sheet.size)
