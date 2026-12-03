"""Footage: probe, cut 9:16 cards / blurred plates / landscape world plates, and automatic checks.
Pure ffmpeg + stdlib (no numpy). Every cut writes <out>.spec.json so unchanged specs are skipped next run."""
import json, os, subprocess

GRADE = "eq=contrast=1.06:saturation={s}:gamma=0.96,colorbalance=rs=0.03:gs=0.0:bs=-0.04:rh=0.03:bh=-0.03"
LUT = None   # path to a .cube file applied before GRADE; set from cfg["grade"]["lut"] by build.py
CARD_W, CARD_H = 720, 1280


def grade(s):
    """Filter chain for the colour grade: optional 3D LUT first, then the template's eq / colour balance."""
    pre = f"lut3d=file='{LUT}'," if LUT else ""
    return pre + GRADE.format(s=s)


def run(args, **kw):
    return subprocess.run(args, capture_output=True, text=True, **kw)


def ff(args):
    r = run(["ffmpeg", "-nostdin", "-v", "error", "-y"] + args)
    if r.returncode:
        raise RuntimeError("ffmpeg failed: " + r.stderr[-800:])


def probe(src):
    """-> (display width, display height, duration). Handles rotation metadata (phone footage)."""
    r = run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
             "stream=width,height:stream_side_data=rotation:stream_tags=rotate:format=duration", "-of", "json", src])
    if r.returncode:
        raise RuntimeError(f"ffprobe failed on {src}: {r.stderr[-300:]}")
    j = json.loads(r.stdout); st = j["streams"][0]
    w, h = st["width"], st["height"]
    rot = 0
    for sd in st.get("side_data_list", []) or []:
        if "rotation" in sd: rot = int(sd["rotation"])
    if "tags" in st and "rotate" in st["tags"]: rot = int(st["tags"]["rotate"])
    if abs(rot) % 180 == 90: w, h = h, w
    return w, h, float(j["format"]["duration"])


def _fresh(out, spec):
    sp = out + ".spec.json"
    spec = dict(spec, lut=LUT)   # a LUT change must re-cut
    if os.path.exists(out) and os.path.exists(sp):
        try:
            return json.load(open(sp)) == spec
        except Exception:
            return False
    return False


def _mark(out, spec):
    json.dump(dict(spec, lut=LUT), open(out + ".spec.json", "w"), ensure_ascii=False)


def card_rect(w, h, z=1.0, y0=None, cx=0.5):
    """9:16 crop rect in source pixels. z = crop height (landscape) or width (portrait) as share of the frame.
    y0 = top as share of frame height (None = centred), cx = horizontal position 0..1 of the free space."""
    if w >= h:   # landscape: card height = z * ih
        ch = h * z; cw = ch * 9 / 16
    else:        # portrait: card width = z * iw
        cw = w * z; ch = cw * 16 / 9
        if ch > h: ch = h; cw = ch * 9 / 16
    cw, ch = int(cw) // 2 * 2, int(ch) // 2 * 2
    x = int((w - cw) * cx)
    y = int((h - ch) / 2) if y0 is None else int(min(max(0, h * y0), h - ch))
    return x, y, cw, ch


def cut_card(src, t, d, out, z=1.0, y0=None, cx=0.5, sat=0.85):
    w, h, dur = probe(src)
    if t + d > dur + 0.01:
        raise ValueError(f"{os.path.basename(out)}: in {t} + {d}s runs past the end of {src} ({dur:.2f}s)")
    x, y, cw, ch = card_rect(w, h, z, y0, cx)
    spec = dict(kind="card", src=src, t=t, d=d, rect=[x, y, cw, ch], sat=sat)
    if not _fresh(out, spec):
        vf = f"crop={cw}:{ch}:{x}:{y},scale={CARD_W}:{CARD_H},setsar=1," + grade(sat) + ",fps=30"
        ff(["-ss", str(t), "-t", str(d), "-i", src, "-map", "0:v:0", "-vf", vf, "-an", "-c:v", "libx264", "-preset", "medium",
            "-crf", "18", "-g", "30", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out])
        _mark(out, spec)
    return dict(src=src, t=t, d=d, w=w, h=h, rect=(x, y, cw, ch), landscape=w > h)


def cut_full(src, t, d, out, z=1.0, cx=0.5, cy=0.5, sat=0.85):
    """Full-frame 1920x1080 shot. z = crop size as share of the frame (1 = whole 16:9 band), cx / cy = position of the
    crop inside the free space (0 = left/top, 1 = right/bottom)."""
    w, h, dur = probe(src)
    if t + d > dur + 0.01:
        raise ValueError(f"{os.path.basename(out)}: in {t} + {d}s runs past the end of {src} ({dur:.2f}s)")
    if w / h >= 16 / 9: ch = h * z; cw = ch * 16 / 9
    else: cw = w * z; ch = cw * 9 / 16
    cw, ch = int(cw) // 2 * 2, int(ch) // 2 * 2
    x, y = int((w - cw) * cx), int((h - ch) * cy)
    spec = dict(kind="full", src=src, t=t, d=d, rect=[x, y, cw, ch], sat=sat)
    if not _fresh(out, spec):
        vf = f"crop={cw}:{ch}:{x}:{y},scale=1920:1080,setsar=1," + grade(sat) + ",fps=30"
        ff(["-ss", str(t), "-t", str(d), "-i", src, "-map", "0:v:0", "-vf", vf, "-an", "-c:v", "libx264", "-preset", "medium",
            "-crf", "18", "-g", "30", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out])
        _mark(out, spec)
    return dict(src=src, t=t, d=d, w=w, h=h, rect=(x, y, cw, ch), landscape=True, full=True)


def cut_plate(src, t, d, out, sat=0.75, crop=None, sigma=6, dark=0.0):
    """640x360 blurred background plate. crop = (x, y, w, h) in source px, default the centred 16:9 band."""
    w, h, dur = probe(src)
    d = min(d, dur - t)
    if crop is None:
        if w / h >= 16 / 9: ch = h; cw = h * 16 / 9
        else: cw = w; ch = w * 9 / 16
        crop = (int((w - cw) / 2), int((h - ch) / 2), int(cw) // 2 * 2, int(ch) // 2 * 2)
    spec = dict(kind="plate", src=src, t=t, d=d, crop=list(crop), sat=sat, sigma=sigma, dark=dark)
    if not _fresh(out, spec):
        x, y, cw, ch = crop
        vf = f"crop={cw}:{ch}:{x}:{y},scale=640:360,setsar=1,gblur=sigma={sigma}," + grade(sat) + (f",eq=brightness={-dark}" if dark else "") + ",fps=30"
        ff(["-ss", str(t), "-t", str(d), "-i", src, "-map", "0:v:0", "-vf", vf, "-an", "-c:v", "libx264", "-crf", "20",
            "-g", "30", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out])
        _mark(out, spec)
    return out


def cut_world(card, out, sat=0.85):
    """Landscape 1920x1080 plate of the same source / instant as a landscape card, framed so the card is a
    full-height sub-rect of it. Returns the card's x and width inside the 1920 frame, or None if not possible."""
    if not card["landscape"]:
        return None
    w, h = card["w"], card["h"]
    x, y, cw, ch = card["rect"]
    wh = ch; ww = wh * 16 / 9
    if ww > w + 1:
        return None
    wx = min(max(0, x + cw / 2 - ww / 2), w - ww)
    spec = dict(kind="world", src=card["src"], t=card["t"], d=card["d"], rect=[int(wx), y, int(ww) // 2 * 2, int(wh) // 2 * 2], sat=sat)
    if not _fresh(out, spec):
        vf = f"crop={int(ww) // 2 * 2}:{int(wh) // 2 * 2}:{int(wx)}:{y},scale=1920:1080,setsar=1," + grade(sat) + ",fps=30"
        ff(["-ss", str(card["t"]), "-t", str(card["d"]), "-i", card["src"], "-map", "0:v:0", "-vf", vf, "-an", "-c:v", "libx264",
            "-crf", "18", "-g", "30", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out])
        _mark(out, spec)
    k = 1920 / ww
    return dict(x=round((x - wx) * k, 2), w=round(cw * k, 2))


# ---------------------------------------------------------------- checks
def _gray_rows(path, t, y, hgt, width):
    """Per-row edge density (0-255) of a band of one frame."""
    r = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-ss", str(t), "-i", path, "-frames:v", "1", "-vf",
                        f"crop={width}:{hgt}:0:{y},format=gray,edgedetect=low=0.1:high=0.3,scale=1:{hgt}:flags=area",
                        "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True)
    return list(r.stdout)


def check_card(path, d, W=CARD_W, H=CARD_H):
    """-> list of warnings: hard cuts, black/fade frames, burnt-in text bands near the top/bottom edge."""
    warn = []
    r = run(["ffmpeg", "-nostdin", "-v", "info", "-i", path, "-vf", "scdet=threshold=14,blackdetect=d=0.03:pix_th=0.08",
             "-an", "-f", "null", "-"])
    for line in r.stderr.splitlines():
        if "lavfi.scd.time" in line or "scd.time" in line:
            try:
                tt = float(line.split("time:")[-1].split()[0])
                if 0.05 < tt < d - 0.07: warn.append(f"硬切 {tt:.2f}s")   # first/last frame boundaries are not cuts
            except Exception:
                pass
        if "black_start" in line:
            seg = line.split("black_start:")[1].split()[0]
            warn.append(f"黑场/淡入淡出 {float(seg):.2f}s")
    for t in (0.2, d / 2, max(0, d - 0.25)):
        top = _gray_rows(path, t, 0, 170, W); bot = _gray_rows(path, t, H - 170, 170, W)
        for name, rows in (("顶部", top), ("底部", bot)):
            busy = sum(1 for v in rows if v > 3)
            if busy >= 10:
                warn.append(f"{name}疑似字幕/水印（{t:.1f}s，{busy} 行）")
    out = []
    for w in warn:
        if w not in out: out.append(w)
    return out


def contact(paths, out, t=None):
    """One-row contact sheet of the middle frame of each clip (for a single look when a check flags something)."""
    tmp = []
    for i, p in enumerate(paths):
        _, _, d = probe(p)
        f = out + f".{i}.png"
        ff(["-ss", str(t if t is not None else d / 2), "-i", p, "-frames:v", "1", "-vf", "scale=180:320", f]); tmp.append(f)
    ins = sum([["-i", f] for f in tmp], [])
    ff(ins + ["-filter_complex", "".join(f"[{i}:v]" for i in range(len(tmp))) + f"hstack=inputs={len(tmp)}" if len(tmp) > 1 else "null", out])
    for f in tmp: os.remove(f)
    return out
