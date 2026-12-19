"""Build tools/labeler.html, a small offline page for drawing the boxes.

Based on the labelling page from my conveyor-vision project. Images without a cylinder
have to be marked with N, otherwise a skipped image would count as a negative.
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>Cylinder labeler</title>
<style>
  body { margin: 0; font: 14px system-ui, sans-serif; background: #15171c; color: #e6e6e6; }
  header { position: sticky; top: 0; left: 0; z-index: 1; padding: 8px 14px; background: #1d2027;
           display: flex; gap: 14px; align-items: center; flex-wrap: wrap; }
  button { padding: 6px 12px; }
  #wrap { position: relative; width: max-content; margin: 12px; cursor: crosshair; line-height: 0; }
  canvas { position: absolute; top: 0; left: 0; }
  #state { font-weight: 600; }
</style></head><body>
<header>
  <button id="prev">Prev</button><button id="next">Next</button>
  <span id="info"></span><span id="state"></span>
  <span>drag = draw | click a box = delete | arrows = move | N = no cylinder | Z = zoom</span>
  <button id="export">Export labels</button><span id="msg"></span>
</header>
<div id="wrap"><img id="img" alt=""><canvas id="canvas"></canvas></div>
<script>
const frames = __FRAMES__;
const KEY = "cylinder_labels";
const store = JSON.parse(localStorage.getItem(KEY) || "{}");
const $ = id => document.getElementById(id);
const img = $("img"), canvas = $("canvas"), ctx = canvas.getContext("2d");
let idx = 0, zoom = 1, start = null, cur = null;

const entry = () => store[frames[idx].name] ||= { boxes: [], negative: false };
const done = name => store[name] && (store[name].boxes.length > 0 || store[name].negative);
const save = () => localStorage.setItem(KEY, JSON.stringify(store));

function layout() {
  const fit = Math.min((innerWidth - 40) / img.naturalWidth, (innerHeight - 80) / img.naturalHeight);
  canvas.width = img.naturalWidth * fit * zoom;
  canvas.height = img.naturalHeight * fit * zoom;
  img.style.width = canvas.width + "px";
  draw();
}
function draw() {
  const W = canvas.width, H = canvas.height, e = entry();
  ctx.clearRect(0, 0, W, H);
  ctx.lineWidth = 2;
  for (const b of e.boxes) { ctx.strokeStyle = "#48d17f"; ctx.strokeRect(b.x * W, b.y * H, b.w * W, b.h * H); }
  if (cur) { ctx.strokeStyle = "#ffd166"; ctx.strokeRect(cur.x * W, cur.y * H, cur.w * W, cur.h * H); }
  $("info").textContent = `${idx + 1}/${frames.length} ${frames[idx].name} (${frames.filter(f => done(f.name)).length} done)`;
  $("state").textContent = e.negative ? "NO CYLINDER" : e.boxes.length ? `${e.boxes.length} boxes` : "not labelled yet";
}
function load(i) { idx = (i + frames.length) % frames.length; zoom = 1; img.src = frames[idx].src; }
function pos(e) {
  const r = canvas.getBoundingClientRect(), clamp = v => Math.min(1, Math.max(0, v));
  return { x: clamp((e.clientX - r.left) / r.width), y: clamp((e.clientY - r.top) / r.height) };
}
img.onload = layout;
addEventListener("resize", layout);
canvas.onmousedown = e => { start = pos(e); cur = null; };
addEventListener("mousemove", e => {
  if (!start) return;
  const p = pos(e);
  cur = { x: Math.min(p.x, start.x), y: Math.min(p.y, start.y), w: Math.abs(p.x - start.x), h: Math.abs(p.y - start.y) };
  draw();
});
addEventListener("mouseup", () => {
  if (!start) return;
  const e = entry();
  if (cur && cur.w * canvas.width > 4 && cur.h * canvas.height > 4) { e.boxes.push(cur); e.negative = false; }
  else {
    // Where boxes overlap, delete the smallest one under the cursor.
    const hits = e.boxes.filter(b => start.x >= b.x && start.x <= b.x + b.w && start.y >= b.y && start.y <= b.y + b.h);
    hits.sort((a, b) => a.w * a.h - b.w * b.h);
    if (hits.length) e.boxes.splice(e.boxes.indexOf(hits[0]), 1);
  }
  start = cur = null; save(); draw();
});
addEventListener("keydown", e => {
  const key = e.key.toLowerCase();  // also works with caps lock on
  if (e.key === "ArrowLeft") load(idx - 1);
  if (e.key === "ArrowRight") load(idx + 1);
  if (key === "z") { zoom = zoom === 1 ? 2.5 : 1; layout(); }
  if (key === "n" && !entry().boxes.length) { entry().negative = !entry().negative; save(); draw(); }
});
$("prev").onclick = () => load(idx - 1);
$("next").onclick = () => load(idx + 1);
$("export").onclick = () => {
  const open = frames.filter(f => !done(f.name)).map(f => f.name);
  if (open.length) { $("msg").textContent = "Not labelled yet: " + open.join(", "); return; }
  const a = document.createElement("a");
  const labels = Object.fromEntries(frames.map(f => [f.name, store[f.name]]));
  a.href = URL.createObjectURL(new Blob([JSON.stringify(labels, null, 1)], { type: "application/json" }));
  a.download = "labels.json"; a.click();
  $("msg").textContent = "saved labels.json";
};
load(0);
</script></body></html>
"""


def main() -> None:
    frames = [{"name": f"{p.parent.name}/{p.name}", "src": f"../{p.relative_to(ROOT).as_posix()}"}
              for p in sorted((ROOT / "dataset" / "images").glob("*/*.jpg"), key=lambda p: p.name)]
    out = ROOT / "tools" / "labeler.html"
    out.write_text(PAGE.replace("__FRAMES__", json.dumps(frames)), encoding="utf-8")
    print(f"built {out} with {len(frames)} images")


if __name__ == "__main__":
    main()
