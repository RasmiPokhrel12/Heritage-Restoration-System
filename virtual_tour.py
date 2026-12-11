import os
import sys
import shutil
import html
import webbrowser

from heritage_lookup import lookup, recognize_image, DB_PATH

# Photos are taken from these folders (originals only, no _aug files)
PHOTO_ROOTS = ['dataset/split/Monuments/train', 'dataset/split/Monuments/val',
               'dataset/split/Monuments/test']
TOUR_DIR = 'tours'
MAX_PHOTOS = 8
IMG_EXT = ('.jpg', '.jpeg', '.png', '.webp')

PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Virtual Tour - {name}</title>
{pannellum_css}
<style>
  body {{ margin:0; font-family: Segoe UI, Arial, sans-serif; background:#1b1612; color:#f3ead9; }}
  header {{ padding:14px 24px; background:#2a211a; border-bottom:2px solid #b8893c; }}
  header h1 {{ margin:0; font-size:22px; color:#e8c27a; }}
  header span {{ font-size:13px; color:#c9b99a; }}
  .wrap {{ display:flex; flex-wrap:wrap; gap:16px; padding:16px 24px; }}
  .viewer-col {{ flex:2 1 560px; min-width:300px; }}
  .info-col {{ flex:1 1 300px; min-width:260px; }}
  #viewer {{ position:relative; width:100%; height:480px; background:#000; overflow:hidden;
            border:1px solid #5a4630; border-radius:6px; cursor:grab; }}
  #viewer img {{ position:absolute; top:0; left:0; transform-origin:0 0; user-select:none;
                -webkit-user-drag:none; max-width:none; }}
  #pano {{ width:100%; height:480px; border-radius:6px; }}
  .hint {{ font-size:12px; color:#c9b99a; margin:6px 0 10px; }}
  .thumbs {{ display:flex; gap:8px; flex-wrap:wrap; }}
  .thumbs img {{ width:90px; height:68px; object-fit:cover; border:2px solid transparent;
                border-radius:4px; cursor:pointer; }}
  .thumbs img.active {{ border-color:#e8c27a; }}
  .card {{ background:#2a211a; border:1px solid #5a4630; border-radius:6px; padding:14px 16px; }}
  .card h2 {{ margin:0 0 6px; font-size:15px; color:#e8c27a; }}
  .card p {{ margin:0 0 12px; font-size:14px; line-height:1.5; }}
  .badge {{ display:inline-block; background:#b8893c; color:#1b1612; padding:2px 8px;
           border-radius:10px; font-size:12px; font-weight:600; }}
</style></head><body>
<header><h1>{name}</h1><span>{category} &middot; {location}</span></header>
<div class="wrap">
  <div class="viewer-col">
    {viewer_html}
    <div class="thumbs" id="thumbs">{thumbs_html}</div>
  </div>
  <div class="info-col">
    <div class="card">
      <span class="badge">{mode}</span>
      <h2 style="margin-top:12px">Description</h2><p>{description}</p>
      <h2>Cultural significance</h2><p>{significance}</p>
    </div>
  </div>
</div>
{scripts}
</body></html>
"""

VIEWER_JS = """
<script>
(function () {
  var photos = %s;
  var box = document.getElementById('viewer');
  if (!box) return;
  var img = document.getElementById('mainimg');
  var scale = 1, x = 0, y = 0, minScale = 1, drag = null;

  function apply() { img.style.transform = 'translate(' + x + 'px,' + y + 'px) scale(' + scale + ')'; }
  function fit() {
    var bw = box.clientWidth, bh = box.clientHeight;
    var iw = img.naturalWidth, ih = img.naturalHeight;
    if (!iw) return;
    minScale = Math.min(bw / iw, bh / ih);
    scale = minScale;
    x = (bw - iw * scale) / 2; y = (bh - ih * scale) / 2;
    apply();
  }
  function show(i) {
    img.onload = fit; img.src = photos[i];
    var t = document.querySelectorAll('#thumbs img');
    for (var k = 0; k < t.length; k++) t[k].className = (k === i) ? 'active' : '';
  }
  box.addEventListener('wheel', function (e) {
    e.preventDefault();
    var r = box.getBoundingClientRect();
    var mx = e.clientX - r.left, my = e.clientY - r.top;
    var ns = Math.min(Math.max(scale * (e.deltaY < 0 ? 1.15 : 1 / 1.15), minScale), minScale * 8);
    x = mx - (mx - x) * (ns / scale); y = my - (my - y) * (ns / scale);
    scale = ns; apply();
  }, { passive: false });
  box.addEventListener('mousedown', function (e) { drag = { x: e.clientX - x, y: e.clientY - y }; box.style.cursor = 'grabbing'; });
  window.addEventListener('mouseup', function () { drag = null; box.style.cursor = 'grab'; });
  window.addEventListener('mousemove', function (e) { if (drag) { x = e.clientX - drag.x; y = e.clientY - drag.y; apply(); } });
  box.addEventListener('dblclick', fit);
  var t = document.querySelectorAll('#thumbs img');
  for (var k = 0; k < t.length; k++) (function (i) { t[i].onclick = function () { show(i); }; })(k);
  window.addEventListener('resize', fit);
  show(0);
})();
</script>
"""


def collect_photos(class_key):
    found = []
    for root in PHOTO_ROOTS:
        d = os.path.join(root, class_key)
        if not os.path.isdir(d):
            continue
        for f in sorted(os.listdir(d)):
            if f.lower().endswith(IMG_EXT) and '_aug' not in f:
                found.append(os.path.join(d, f))
    return found[:MAX_PHOTOS]


def build_tour(class_key):
    """Builds tours/<class_key>/index.html and returns its path (or None)."""
    info = lookup(class_key)
    if info is None:
        print(f"No heritage record for '{class_key}'.")
        return None
    if not info['has_virtual_tour']:
        print(f"{info['name']} is an artifact - virtual tours are for monuments only.")
        return None

    out_dir = os.path.join(TOUR_DIR, class_key)
    os.makedirs(out_dir, exist_ok=True)

    # Real 360 panorama, if the user has supplied one at the DB path (tours/<class>.jpg)
    pano_src = info['tour_path']
    has_pano = bool(pano_src) and os.path.isfile(pano_src)

    photo_files = []
    for i, src in enumerate(collect_photos(class_key), 1):
        dst_name = f"photo{i}{os.path.splitext(src)[1].lower()}"
        shutil.copy(src, os.path.join(out_dir, dst_name))
        photo_files.append(dst_name)

    if not has_pano and not photo_files:
        print(f"No photos found for {class_key} - nothing to show.")
        return None

    thumbs = ''.join(f'<img src="{p}" alt="photo {i + 1}">' for i, p in enumerate(photo_files))

    if has_pano:
        shutil.copy(pano_src, os.path.join(out_dir, 'panorama.jpg'))
        pannellum_css = '<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/pannellum/2.5.6/pannellum.css">'
        viewer_html = '<div id="pano"></div><div class="hint">Drag to look around, scroll to zoom.</div>'
        scripts = ('<script src="https://cdnjs.cloudflare.com/ajax/libs/pannellum/2.5.6/pannellum.js"></script>'
                   '<script>pannellum.viewer("pano",{type:"equirectangular",panorama:"panorama.jpg",autoLoad:true});</script>')
        mode = '360&deg; Panorama'
        thumbs = ''  # thumbnails only drive the photo viewer
    else:
        import json
        pannellum_css = ''
        viewer_html = ('<div id="viewer"><img id="mainimg" alt="monument"></div>'
                       '<div class="hint">Scroll to zoom, drag to pan, double-click to reset.</div>')
        scripts = VIEWER_JS % json.dumps(photo_files)
        mode = 'Photo Tour'

    page = PAGE.format(
        name=html.escape(info['name']), category=html.escape(info['category']),
        location=html.escape(info['location']), description=html.escape(info['description']),
        significance=html.escape(info['cultural_significance']), mode=mode,
        viewer_html=viewer_html, thumbs_html=thumbs, scripts=scripts, pannellum_css=pannellum_css)

    out_path = os.path.join(out_dir, 'index.html')
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(page)
    return out_path


def main():
    if not os.path.exists(DB_PATH):
        print(f"{DB_PATH} not found. Run build_heritage_db.py first.")
        return
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python virtual_tour.py Nyatapola             (by class name)")
        print("  python virtual_tour.py \"path\\to\\image.jpg\"    (recognize, then open tour)")
        return

    arg = sys.argv[1]
    if os.path.isfile(arg):
        class_key, conf = recognize_image(arg)
        print(f"Recognized as: {class_key} ({conf:.1f}%)")
    else:
        class_key = arg

    path = build_tour(class_key)
    if path:
        print(f"Tour created: {path}")
        webbrowser.open('file://' + os.path.abspath(path))


if __name__ == '__main__':
    main()