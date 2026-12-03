"""Automatic clip picking: scan a footage folder, split every file into shots, score candidate windows (no hard cut,
no black/fade, no caption band, not too dark), spread picks across sources, and fill a template layout.
Pure ffmpeg + stdlib. Scan results are cached per file (path + size + mtime) next to the output config."""
import json, os, re, shutil, subprocess, tempfile
from concurrent.futures import ThreadPoolExecutor
from .media import probe, card_rect, CARD_W, CARD_H

VIDEO_EXT = (".mp4", ".mov", ".m4v", ".mkv", ".mts")
LABELS = [  # keyword in path -> label, group ("inst" instrument close-up, "live" stage / concert, "talk" interview)
    (r"吉他|guitar|指弹|弹唱", "吉他", "inst"), (r"钢琴|piano", "钢琴", "inst"), (r"古筝|guzheng", "古筝", "inst"),
    (r"琵琶|pipa", "琵琶", "inst"), (r"架子鼓|鼓|drum", "架子鼓", "inst"), (r"小提琴|violin", "小提琴", "inst"),
    (r"萨克斯|sax", "萨克斯", "inst"), (r"尤克里里|ukulele", "尤克里里", "inst"), (r"声乐|唱|vocal", "声乐", "inst"),
    (r"采访|访谈|interview|口播", "采访", "talk"), (r"音乐会|演出|舞台|草坪|concert|live", "现场", "live"),
]
GROUP_NAME = {"inst": "乐器特写", "live": "现场全景", "talk": "采访", "misc": "更多画面"}


def label_of(path):
    for pat, lab, grp in LABELS:
        if re.search(pat, path, re.I): return lab, grp
    return "", "misc"


def list_videos(folder, exclude=()):
    out = []
    for root, dirs, files in os.walk(folder):
        dirs[:] = [d for d in dirs if not d.startswith((".", "_"))]
        for f in sorted(files):
            if f.startswith(".") or not f.lower().endswith(VIDEO_EXT): continue
            p = os.path.join(root, f)
            if any(e and e in p for e in exclude): continue
            out.append(p)
    return out


def scan_file(path):
    """-> dict(w, h, dur, cuts[], black[(a, b)]) using a 10 fps low-res pass (fast; prep re-checks at full rate)."""
    w, h, dur = probe(path)
    r = subprocess.run(["ffmpeg", "-nostdin", "-v", "info", "-hwaccel", "videotoolbox", "-i", path, "-an", "-vf",
                        "fps=10,scale=320:-2,scdet=threshold=12,blackdetect=d=0.1:pix_th=0.08", "-f", "null", "-"],
                       capture_output=True, text=True)
    cuts, black = [], []
    for line in r.stderr.splitlines():
        if "lavfi.scd.time" in line:
            try: cuts.append(float(line.split("lavfi.scd.time:")[1].split()[0]))
            except Exception: pass
        if "black_start" in line:
            try:
                a = float(line.split("black_start:")[1].split()[0]); b = float(line.split("black_end:")[1].split()[0]); black.append((a, b))
            except Exception: pass
    return dict(w=w, h=h, dur=dur, cuts=sorted(set(round(c, 2) for c in cuts)), black=black)


SHARP_W, SHARP_H = CARD_W // 2, CARD_H // 2   # clarity is measured at 360x640
SHARP_MIN = 12.0    # laplacian variance (360x640) below this = blurred. gt2 out-of-focus tail: 3-7; in-focus: 80-90
OCR_BIN = os.path.expanduser("~/.cache/brand-promo-15s/ocr_vision")
OCR_SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ocr_vision.swift")
TOP_BAND, BOT_BAND = 0.12, 0.75   # caption zone: text entirely above 12% of the card height, or starting below 75%


def ensure_ocr():
    """Build the Apple Vision OCR helper once (swiftc, no third-party packages)."""
    if not os.path.exists(OCR_BIN):
        os.makedirs(os.path.dirname(OCR_BIN), exist_ok=True)
        subprocess.run(["swiftc", "-O", OCR_SRC, "-o", OCR_BIN], check=True, capture_output=True)
    return OCR_BIN


def caption_flags(path, windows, rect, tmp):
    """OCR the middle frame of each (t, d) window in one batch. -> (flags, error). flags[i] is True when window i has
    text in the caption zone. If OCR is unavailable (no swiftc / helper crash) flags are all False and error says why,
    so the scan keeps going without caption detection instead of dropping the file."""
    x, y, cw, ch = rect
    imgs = []
    for i, (t, d) in enumerate(windows):
        p = os.path.join(tmp, f"ocr_{i:03d}.png")
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", str(t + d / 2), "-i", path, "-frames:v", "1", "-vf",
                        f"crop={cw}:{ch}:{x}:{y},scale={CARD_W}:{CARD_H}", p], capture_output=True)
        imgs.append(p)
    try:
        r = subprocess.run([ensure_ocr()] + imgs, capture_output=True, text=True, check=False)
        res = json.loads(r.stdout) if r.stdout.strip() else []
        err = None if r.returncode == 0 else (r.stderr or "ocr 退出码 %d" % r.returncode)[-200:]
    except Exception as e:   # swiftc missing, or helper crashed
        res, err = [], f"OCR 不可用，本次没做字幕检测：{str(e)[:160]}"
    flags = []
    for i in range(len(imgs)):
        hit = False
        rec = res[i] if i < len(res) else None
        for it in (rec or {}).get("items", []):
            txt = re.sub(r"[\W_]+", "", it["text"])
            if len(txt) < 2 or it["conf"] < 0.3: continue
            if it["y"] + it["h"] <= TOP_BAND or it["y"] >= BOT_BAND: hit = True
        flags.append(hit)
    for p in imgs:
        if os.path.exists(p): os.remove(p)
    return flags, err


def _lap_var(px, W, H):
    """Variance of the 4-neighbour Laplacian over the interior of a W×H gray buffer (pure python)."""
    s = s2 = n = 0
    for yy in range(1, H - 1, 2):
        row = yy * W
        for xx in range(1, W - 1, 2):
            i = row + xx
            l = 4 * px[i] - px[i - 1] - px[i + 1] - px[i - W] - px[i + W]
            s += l; s2 += l * l; n += 1
    m = s / n
    return s2 / n - m * m


def _frame_stats(path, t, rect, w, h):
    """Mean luma and laplacian sharpness of the 9:16 crop at time t (caption text is checked separately by OCR)."""
    x, y, cw, ch = rect
    r = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-ss", str(t), "-i", path, "-frames:v", "1", "-vf",
                        f"crop={cw}:{ch}:{x}:{y},scale={SHARP_W}:{SHARP_H},format=gray",
                        "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True)
    px = r.stdout
    if len(px) < SHARP_W * SHARP_H: return None
    return dict(luma=sum(px) / len(px), sharp=_lap_var(px, SHARP_W, SHARP_H))


def candidates(path, info, win=3.0, min_len=1.6, per_file=6):
    """Shots -> windows. Each window sits inside one shot, 0.2 s away from its edges and from black."""
    dur = info["dur"]; edges = [0.0] + info["cuts"] + [dur]
    shots = []
    for a, b in zip(edges, edges[1:]):
        a2, b2 = a + 0.2, b - 0.2
        for ba, bb in info["black"]:
            if ba <= a2 < bb: a2 = bb + 0.2
            if ba < b2 <= bb: b2 = ba - 0.2
        if b2 - a2 >= min_len: shots.append((round(a2, 2), round(b2, 2)))
    shots.sort(key=lambda s: -(s[1] - s[0]))
    shots = sorted(shots[:per_file * 2], key=lambda s: s[0])
    out = []
    for a, b in shots:
        d = round(min(win, b - a), 2); t = round(a + (b - a - d) / 2, 2)
        out.append((t, d))
    return out


def score(path, info, t, d):
    w, h = info["w"], info["h"]
    rect = card_rect(w, h, 1.0 if w >= h else 1.0)
    st = _frame_stats(path, t + d / 2, rect, w, h)
    if not st: return None
    s = min(d, 3.0) * 10
    flags = []
    if st["luma"] < 28: s -= 25; flags.append("太暗")
    elif st["sharp"] < SHARP_MIN: s -= 25; flags.append("模糊")
    return dict(score=round(s, 1), flags=flags, luma=round(st["luma"]), sharp=round(st["sharp"], 1), rect=rect)


def scan_folder(folder, cache_path, exclude=(), workers=4, log=print, last=0):
    """last > 0: only the last N files by name (sorted), e.g. the tail of a camera roll."""
    files = list_videos(folder, exclude)
    if last: files = sorted(files, key=lambda p: os.path.basename(p))[-last:]
    cache = json.load(open(cache_path)) if os.path.exists(cache_path) else {}
    def key(p):
        st = os.stat(p); return f"{p}|{st.st_size}|{int(st.st_mtime)}|ocr2"
    todo = [p for p in files if key(p) not in cache]
    log(f"素材 {len(files)} 个视频，需要扫描 {len(todo)} 个（其余用缓存）")
    tmp = tempfile.mkdtemp(prefix="pick_ocr_")
    def job(p):
        sub = tempfile.mkdtemp(dir=tmp)   # one scratch dir per file: jobs run in parallel
        try:
            info = scan_file(p)
            wins = candidates(p, info)
            w, h = info["w"], info["h"]; rect = card_rect(w, h)
            flags, ocr_err = caption_flags(p, wins, rect, sub)
            cands = []
            for (t, d), cap in zip(wins, flags):
                sc = score(p, info, t, d)
                if not sc: continue
                if cap: sc["score"] -= 20; sc["flags"].append("疑似字幕(OCR)")
                cands.append(dict(t=t, d=d, **sc))
            return p, dict(info=info, cands=cands, **({"ocr_error": ocr_err} if ocr_err else {}))
        except Exception as e:
            return p, dict(error=str(e)[:200])
        finally:
            shutil.rmtree(sub, ignore_errors=True)
    with ThreadPoolExecutor(workers) as ex:
        for i, (p, res) in enumerate(ex.map(job, todo)):
            cache[key(p)] = res
            log(f"  [{i + 1}/{len(todo)}] {os.path.basename(p)}  {len(res.get('cands', []))} 段" + (f"  ⚠ {res['error']}" if "error" in res else ""))
            json.dump(cache, open(cache_path, "w"), ensure_ascii=False)
    shutil.rmtree(tmp, ignore_errors=True)
    return {k.split("|")[0]: v for k, v in cache.items() if k.split("|")[0] in files}


TARGET_CLIPS = {"fan": 24, "carousel": 36, "flipbook": 30, "promo": 12}  # clips a template can use (layout sizes)


def per_source_cap(template, n_files, lo=2, hi=6):
    """Adaptive cap: spread the template's clip need over the files, clamped to [lo, hi]."""
    need = TARGET_CLIPS[template]
    return max(lo, min(hi, -(-need // max(1, n_files))))


def pool(scanned, root, per_src=4):
    """Flatten into a ranked clip pool with ids, labels, groups. At most per_src per source, spread through the file."""
    clips = []
    for p, res in scanned.items():
        if "cands" not in res: continue
        lab, grp = label_of(os.path.relpath(p, root))
        info = res["info"]; land = info["w"] >= info["h"]
        good = sorted([c for c in res["cands"] if not c["flags"]], key=lambda c: -c["score"])[:per_src]
        for c in sorted(good, key=lambda c: c["t"]):
            clips.append(dict(src=p, t=c["t"], d=c["d"], label=lab, group=grp, landscape=land, score=c["score"]))
    # ids: two letters of the label group + running number
    pre = {"inst": "c", "live": "l", "talk": "i", "misc": "m"}; n = {}
    for c in clips:
        k = pre[c["group"]]; n[k] = n.get(k, 0) + 1; c["id"] = f"{k}{n[k]}"
    return clips


def _spread(cl, k):
    """Pick k clips, round-robin over sources so neighbours come from different files."""
    by = {}
    for c in sorted(cl, key=lambda c: -c["score"]): by.setdefault(c["src"], []).append(c)
    order, out = list(by.values()), []
    while len(out) < k and any(order):
        for lst in order:
            if lst and len(out) < k: out.append(lst.pop(0))
    return out


def _diverse_labels(cl, k):
    """k clips with as many different labels as possible (for fan / ring / pages / reel)."""
    by = {}
    for c in _spread(cl, len(cl)): by.setdefault(c["label"] or "?", []).append(c)
    out = []
    while len(out) < k and any(by.values()):
        for lst in by.values():
            if lst and len(out) < k: out.append(lst.pop(0))
    return out


def _hero(cl):
    ok = [c for c in cl if c["d"] >= 2.9 and c["group"] == "inst"] or [c for c in cl if c["d"] >= 2.9] or cl
    return sorted(ok, key=lambda c: (not c["landscape"], -c["score"]))[0]


def layout(template, clips):
    """-> (layout dict, ids used, notes[])."""
    inst = [c for c in clips if c["group"] == "inst"]; live = [c for c in clips if c["group"] == "live"]
    talk = [c for c in clips if c["group"] == "talk"]; misc = [c for c in clips if c["group"] == "misc"]
    notes = []
    if len(clips) < 12: notes.append(f"只挑出 {len(clips)} 段可用画面，模版至少要 12 段左右：多放些素材，或者用 --win 2 缩短每段")
    hero = _hero(clips)
    if not hero["landscape"]: notes.append(f"主角 {hero['id']} 是竖版素材：结尾会用全高居中 + 模糊铺底，不会展开成横版全景")
    main = inst or misc or clips
    if template == "fan":
        fan = [c["id"] for c in _diverse_labels(main, 9)]
        groups = []
        for name, cl, cols in ((GROUP_NAME["inst"], inst + misc, 4), (GROUP_NAME["live"], live, 3), (GROUP_NAME["talk"], talk, 1)):
            pick = _spread(cl, {4: 12, 3: 9, 1: 3}[cols])
            if pick: groups.append(dict(name=name, cols=min(cols, len(pick)), clips=[c["id"] for c in pick]))
        if not any(hero["id"] in g["clips"] for g in groups):
            g = groups[0]; g["clips"] = [hero["id"]] + g["clips"][:-1] if len(g["clips"]) >= 12 else [hero["id"]] + g["clips"]
        L = dict(fan=fan, groups=groups, hero=hero["id"])
    elif template == "carousel":
        ring = [c["id"] for c in _diverse_labels(clips, 12)]
        helix = [c["id"] for c in sorted(_spread([c for c in clips if c["id"] != hero["id"]], 24), key=lambda c: (c["group"], c["label"]))]
        L = dict(ring=ring, helix=helix, hero=hero["id"])
    elif template == "flipbook":
        groups = []
        for grp in ("inst", "talk", "live", "misc"):
            cl = [c for c in clips if c["group"] == grp]
            pick = _spread(cl, {"inst": 15, "talk": 6, "live": 6, "misc": 3}[grp])
            if pick: groups.append(dict(name=GROUP_NAME[grp], clips=[c["id"] for c in pick]))
        # top up from whatever is left so the wall reaches 12+ even when footage has no instrument keywords
        used = {i for g in groups for i in g["clips"]}
        rest = [c for c in clips if c["id"] not in used]
        total = sum(len(g["clips"]) for g in groups)
        if total < 15 and rest:
            extra = [c["id"] for c in _spread(rest, 15 - total)]
            if groups: groups[-1]["clips"] += extra
            else: groups.append(dict(name=GROUP_NAME["misc"], clips=extra))
        allg = sum([g["clips"] for g in groups], [])[:30]
        if hero["id"] not in allg: groups[0]["clips"] = [hero["id"]] + groups[0]["clips"][:-1 if len(allg) >= 30 else None]
        pages = [c["id"] for c in _diverse_labels(main, 13) if c["id"] != hero["id"]][:13]
        pages.append(groups[0]["clips"][-1])
        L = dict(pages=pages, groups=groups, hero=hero["id"])
    elif template == "promo":
        reel = [c["id"] for c in _diverse_labels(main, 4)]
        comp = [c for c in _spread([c for c in clips if c["id"] not in reel], 5)]
        guides = ["leading", "diagonal", "triangle", "vertical", "center"]
        stats = [c for c in _spread([c for c in clips if c["landscape"] and c["id"] not in reel + [x["id"] for x in comp]], 3)]
        if len(stats) < 1: notes.append("promo 的数字段需要横版素材，没找到")
        L = dict(reel=reel, compose=[dict(clip=c["id"], guide=g) for c, g in zip(comp, guides)], stats=[c["id"] for c in stats])
        for c in stats: c["full"] = True
    else:
        raise ValueError(template)
    ids = set()
    for v in L.values():
        if isinstance(v, str): ids.add(v)
        else:
            for x in v:
                if isinstance(x, str): ids.add(x)
                elif "clips" in x: ids.update(x["clips"])
                elif "clip" in x: ids.add(x["clip"])
    return L, ids, notes


def contact_sheet(clips, ids, out):
    """Middle frame of every picked clip, 9:16 crop, id burnt in, 8 per row."""
    tmp = out + "_f"; os.makedirs(tmp, exist_ok=True)
    font = next((f for f in ("/System/Library/Fonts/Supplemental/Arial.ttf", "/System/Library/Fonts/Helvetica.ttc") if os.path.exists(f)), None)
    sel = [c for c in clips if c["id"] in ids]
    for i, c in enumerate(sel):
        w, h, _ = probe(c["src"]); x, y, cw, ch = card_rect(w, h)
        if c.get("full"):
            vf = "scale=180:-2,pad=180:320:0:(oh-ih)/2"
        else:
            vf = f"crop={cw}:{ch}:{x}:{y},scale=180:320"
        if font: vf += f",drawtext=fontfile={font}:text='{c['id']}':x=8:y=8:fontsize=26:fontcolor=white:box=1:boxcolor=black@0.6"
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", str(c["t"] + c["d"] / 2), "-i", c["src"], "-frames:v", "1",
                        "-vf", vf, os.path.join(tmp, f"{i:03d}.png")], capture_output=True)
    rows = (len(sel) + 7) // 8
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", os.path.join(tmp, "%03d.png"), "-vf", f"tile=8x{rows}:color=0x0c0a08",
                    "-frames:v", "1", out], capture_output=True)
    for f in os.listdir(tmp): os.remove(os.path.join(tmp, f))
    os.rmdir(tmp)
    return out
