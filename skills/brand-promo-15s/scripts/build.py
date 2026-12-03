#!/usr/bin/env python3
"""15 s brand promo builder.  python3 build.py <config.json> <step>
usage:  python3 build.py new <footage folder> <template> [--out cfg.json] [--music bgm] [--exclude a,b]
        python3 build.py <config.json> <step>
steps:
  music    analyse the BGM, list drop-window candidates (writes <work>/music.md). Needed when music.from is not set.
  prep     cut every card / plate from the source footage, run the checks (writes <work>/report.md)
  gen      write the hyperframes project and run `hyperframes check`
  preview  gen + draft render to <output>_preview.mp4
  final    gen + delivery render to <output>, loudness-normalised
  all      prep + preview
"""
import glob, importlib, json, os, subprocess, sys, time

# tools installed by envcheck.py / node in ~/.local may not be on the login shell's PATH
for _p in reversed([os.path.expanduser("~/.local/bin")] + sorted(glob.glob(os.path.expanduser("~/.local/node/*/bin")))):
    if os.path.isdir(_p):
        os.environ["PATH"] = _p + os.pathsep + os.environ.get("PATH", "")

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from lib import media, music                                            # noqa: E402
from lib.common import palette, Grid, scaffold, index_html, r3, DROP    # noqa: E402

TEMPLATES = ["promo", "promo_wide", "flipbook", "carousel", "fan"]
HF = ["npx", "--yes", "hyperframes@0.8.225"]


def load(path):
    cfg = json.load(open(path))
    cfg["_dir"] = os.path.dirname(os.path.abspath(path))
    t = cfg.get("template")
    if t not in TEMPLATES:
        sys.exit(f"template 必须是 {TEMPLATES} 之一，收到 {t!r}")
    try:
        mod = importlib.import_module(f"templates.{t}")
    except ModuleNotFoundError:
        sys.exit(f"模版 {t} 还没有实现")
    absp = lambda p: p if os.path.isabs(p) else os.path.normpath(os.path.join(cfg["_dir"], p))
    cfg["project"] = absp(cfg.get("project", f"./{t}_project"))
    cfg["output"] = absp(cfg.get("output", f"./{t}.mp4"))
    cfg["work"] = os.path.join(cfg["project"], "_work")
    root = cfg.get("footage_root", "")
    for c in cfg.get("clips", {}).values():
        c["src"] = c["src"] if os.path.isabs(c["src"]) else os.path.join(root or cfg["_dir"], c["src"])
    for p in (cfg.get("plates") or {}).values():
        if p and "src" in p and not os.path.isabs(p["src"]): p["src"] = os.path.join(root or cfg["_dir"], p["src"])
    cfg["music"]["src"] = absp(cfg["music"]["src"])
    lut = (cfg.get("grade") or {}).get("lut")
    media.LUT = absp(lut) if lut else None   # every cut in this run uses the same look
    if not os.path.isfile(cfg["music"]["src"]):
        sys.exit(f"music.src 不存在: {cfg['music']['src']}\n请在配置里把 music.src 改成 BGM 文件的路径（new 命令用 --music 指定；不急可以先留着，但 prep 之前必须填）")
    if lut and not os.path.isfile(media.LUT):
        sys.exit(f"grade.lut 不存在: {media.LUT}")
    err = mod.validate(cfg)
    missing = [c for c in mod.clips_used(cfg["layout"]) if c not in cfg.get("clips", {})]
    if missing: err.append("clips 里缺少: " + ", ".join(missing))
    if err:
        sys.exit("配置有问题:\n- " + "\n- ".join(err))
    os.makedirs(cfg["work"], exist_ok=True)
    cfg["_mod"] = mod
    return cfg, mod


def step_music(cfg):
    M = cfg["music"]; wd = os.path.join(cfg["work"], "music")
    beats, audio = music.analyse(M["src"], wd)
    cands = music.candidates(beats, audio)
    md = [f"# BGM 候选：{os.path.basename(M['src'])}", f"时长 {audio['duration']}s，{audio['loudness']['lufsIntegrated']} LUFS，全曲 {audio['bpm']['value']} BPM", ""]
    for i, c in enumerate(cands):
        clip = os.path.join(wd, f"cand{i + 1}.m4a")
        media.ff(["-ss", str(c["frm"]), "-t", "15", "-i", os.path.join(wd, "full.m4a"), "-af", "afade=t=in:d=0.04,afade=t=out:st=14.4:d=0.6",
                  "-c:a", "aac", "-b:a", "192k", clip])
        md.append(f"- 候选 {i + 1}: \"from\": {c['frm']}  → drop 在原曲 {c['drop']}s；起伏 +{c['rise']}dB，后段 {c['sustain']}dB，{c['bpm']} BPM；试听 {clip}")
    open(os.path.join(wd, "music.md"), "w").write("\n".join(md))
    print("\n".join(md))
    return cands


def music_grid(cfg):
    M = cfg["music"]; wd = os.path.join(cfg["work"], "music")
    beats, audio = music.analyse(M["src"], wd)
    frm = M.get("from")
    if frm is None:
        c = music.candidates(beats, audio, 1)
        if not c: sys.exit("找不到合适的 drop，请在 music.from 里手动指定窗口起点")
        frm = c[0]["frm"]; print(f"music.from 未指定，自动用得分最高的窗口 {frm}")
    m4a, grid = music.window(beats, audio, float(frm), wd, align=getattr(cfg.get("_mod"), "DROP_ALIGN", True))
    json.dump(grid, open(os.path.join(cfg["work"], "grid.json"), "w"))
    return m4a, grid


def step_prep(cfg, mod):
    V = os.path.join(cfg["project"], "assets", "v")
    scaffold(cfg["project"], cfg["template"])
    sat = cfg.get("grade", {}).get("saturation", 0.85)
    info, rep = {}, ["# 素材检查", ""]
    used = mod.clips_used(cfg["layout"])
    for cid in used:
        c = cfg["clips"][cid]
        out = os.path.join(V, cid + ".mp4")
        if c.get("kind") == "full":
            info[cid] = media.cut_full(c["src"], c["in"], c["dur"], out, c.get("zoom", 1.0), c.get("cx", 0.5), c.get("cy", 0.5), c.get("saturation", sat))
            w = media.check_card(out, c["dur"], 1920, 1080)
        else:
            info[cid] = media.cut_card(c["src"], c["in"], c["dur"], out, c.get("zoom", 1.0), c.get("y0"), c.get("cx", 0.5), c.get("saturation", sat))
            w = media.check_card(out, c["dur"])
        info[cid]["label"] = c.get("label", "")
        rep.append(f"- {cid}  {os.path.basename(c['src'])} @{c['in']}s {c['dur']}s" + ("  ⚠ " + "；".join(w) if w else "  ✓"))
    hero = cfg["layout"].get("hero")
    hinfo = {}
    if hero:
        hc = info[hero]
        world = None if cfg["layout"].get("hero_mode") == "blur" else media.cut_world(hc, os.path.join(V, hero + "_W.mp4"), sat)
        if world:
            hinfo = dict(world=world, x=world["x"], w=world["w"]); rep.append(f"\n主角 {hero}：横版原片 → 全屏展开（卡片在全景 x={world['x']}）")
        else:
            media.cut_plate(os.path.join(V, hero + ".mp4"), 0, hc["d"], os.path.join(V, hero + "_P.mp4"), sat=1.0, crop=(0, 437, 720, 405), sigma=8, dark=0.06)
            hinfo = dict(world=None, x=r3(960 - 1080 * 9 / 32), w=r3(1080 * 9 / 16)); rep.append(f"\n主角 {hero}：竖版原片 → 全高居中 + 同镜头模糊铺底")
    for cid, sig, dk in getattr(mod, "blurs", lambda L: [])(cfg["layout"]):     # template-specific blurred copies of cards
        media.cut_plate(os.path.join(V, cid + ".mp4"), 0, info[cid]["d"], os.path.join(V, cid + "_B.mp4"), sat=0.9, sigma=sig, dark=dk)
    plates = {}
    for k in ("wall", "end", "intro"):
        p = (cfg.get("plates") or {}).get(k)
        if p:
            plates[k] = f"plate_{k}.mp4"
            media.cut_plate(p["src"], p.get("in", 0), p.get("dur", 4.0), os.path.join(V, plates[k]), sat=p.get("saturation", 0.75))
        elif hero:
            plates[k] = hero + "_P.mp4"
            if not os.path.exists(os.path.join(V, plates[k])):
                media.cut_plate(os.path.join(V, hero + ".mp4"), 0, info[hero]["d"], os.path.join(V, plates[k]), sat=1.0, crop=(0, 437, 720, 405), sigma=8, dark=0.06)
    json.dump(dict(clips=info, hero=hinfo, plates=plates), open(os.path.join(cfg["work"], "prep.json"), "w"), ensure_ascii=False, indent=1)
    flagged = [l for l in rep if "⚠" in l]
    rep.insert(1, f"共 {len(used)} 张卡，{len(flagged)} 张有提示（硬切/黑场/字幕是自动检测，有误报，请对有 ⚠ 的卡抽帧确认）")
    open(os.path.join(cfg["work"], "report.md"), "w").write("\n".join(rep))
    print("\n".join(rep[:2] + flagged))


def step_gen(cfg, mod):
    pj = os.path.join(cfg["work"], "prep.json")
    if not os.path.exists(pj): step_prep(cfg, mod)
    prep = json.load(open(pj))
    m4a, grid = music_grid(cfg)
    import shutil; shutil.copy(m4a, os.path.join(cfg["project"], "assets", "music.m4a"))
    P = palette(cfg.get("brand"))
    ctx = dict(P=P, grid=Grid(grid["beats"]), copy=cfg.get("copy", {}), layout=cfg["layout"], clips=prep["clips"],
               hero=prep["hero"], plates=prep["plates"], sfx_gain=cfg.get("sfx_gain", 1.0), cfg=cfg)
    res = mod.build(ctx)
    for name, src in res["comps"].items():
        open(os.path.join(cfg["project"], "compositions", name + ".html"), "w", encoding="utf-8").write(src)
    note = f"{P['name']} · {mod.TITLE} · {os.path.basename(cfg['music']['src'])} from {grid['frm']} s · drop {DROP} s · generated by brand-promo-15s"
    open(os.path.join(cfg["project"], "index.html"), "w", encoding="utf-8").write(index_html(P, res["hosts"], res["sfx"], note))
    json.dump(dict(times=res.get("times"), hosts=res["hosts"]), open(os.path.join(cfg["work"], "timing.json"), "w"), ensure_ascii=False)
    r = subprocess.run(HF + ["check"], cwd=cfg["project"], capture_output=True, text=True)
    open(os.path.join(cfg["work"], "check.log"), "w").write(r.stdout + r.stderr)
    issues = [l.strip() for l in (r.stdout + r.stderr).splitlines() if ("✗" in l or "⚠" in l) and "rotation_pivot" not in l]
    print(f"check {'通过' if r.returncode == 0 else '失败'}；{len(issues)} 条提示（日志 {cfg['work']}/check.log）")
    kinds = {}
    for l in issues:
        k = l.split(":")[0].replace("⚠", "").replace("✗", "").strip().split()[-1]
        kinds.setdefault(k, []).append(l)
    for k, ls in kinds.items():
        print(f"  {ls[0][:170]}" + (f"  （同类共 {len(ls)} 条）" if len(ls) > 1 else ""))
    if r.returncode: sys.exit(1)


def render(cfg, quality, out):
    t = time.time()
    r = subprocess.run(HF + ["render", "-q", quality, "-o", out], cwd=cfg["project"], capture_output=True, text=True)
    open(os.path.join(cfg["work"], f"render_{quality}.log"), "w").write(r.stdout + r.stderr)
    if r.returncode: sys.exit(f"渲染失败，见 {cfg['work']}/render_{quality}.log")
    return round(time.time() - t)


def loudness(path):
    r = subprocess.run(["ffmpeg", "-nostats", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True)
    I = [l for l in r.stderr.splitlines() if l.strip().startswith("I:")]
    pk = [l for l in r.stderr.splitlines() if l.strip().startswith("Peak:")]
    return (I[-1].split()[1] if I else "?"), (pk[-1].split()[1] if pk else "?")


def step_render(cfg, final):
    out = cfg["output"] if final else os.path.splitext(cfg["output"])[0] + "_preview.mp4"
    os.makedirs(os.path.dirname(out), exist_ok=True)
    sec = render(cfg, "delivery" if final else "draft", out)
    target = cfg.get("loudness", -14)
    if final and target is not None:
        tmp = out + ".tmp.mp4"
        media.ff(["-i", out, "-c:v", "copy", "-af", f"loudnorm=I={target}:TP=-1.5:LRA=11", "-c:a", "aac", "-b:a", "256k", "-ar", "48000",
                  "-t", "15", "-movflags", "+faststart", tmp])
        os.replace(tmp, out)
    w, h, d = media.probe(out); I, pk = loudness(out)
    print(f"成功 · {d:.2f}s · {w}×{h} · {I} LUFS · 峰值 {pk} dBFS · 用时 {sec}s → {out}")


def step_new(argv):
    """new <footage folder> <template> [--out cfg.json] [--music file] [--exclude a,b] [--win 3] [--last N]"""
    import argparse
    from lib import pick
    ap = argparse.ArgumentParser(prog="build.py new")
    ap.add_argument("folder"); ap.add_argument("template", choices=TEMPLATES)
    ap.add_argument("--out"); ap.add_argument("--music", default=""); ap.add_argument("--exclude", default="")
    ap.add_argument("--win", type=float, default=3.0)
    ap.add_argument("--last", type=int, default=0, help="only the last N files by name (sample run)")
    a = ap.parse_args(argv)
    folder = os.path.abspath(a.folder)
    out = os.path.abspath(a.out or f"./{a.template}.json")
    base = os.path.splitext(out)[0]
    if a.win != 3.0:
        _c = pick.candidates; pick.candidates = lambda p, i, **k: _c(p, i, win=a.win, min_len=min(1.6, a.win))
    scanned = pick.scan_folder(folder, base + "_scan.json", [e.strip() for e in a.exclude.split(",") if e.strip()], last=a.last)
    n_src = sum(1 for v in scanned.values() if "cands" in v)
    clips = pick.pool(scanned, folder, per_src=pick.per_source_cap(a.template, n_src))
    L, ids, notes = pick.layout(a.template, clips)
    ex = json.load(open(os.path.join(os.path.dirname(HERE), "examples", {"fan": "fan_xiandu_v3", "carousel": "carousel_xiandu_v2",
                                                                         "flipbook": "flipbook_xiandu_v1", "promo": "promo_xiandu"}[a.template] + ".json")))
    cfg = dict(template=a.template, project=f"./{a.template}_project", output=f"./{a.template}.mp4", footage_root=folder,
               music=dict(src=os.path.abspath(a.music) if a.music else "TODO: BGM 文件路径"), brand=ex["brand"], copy=ex["copy"], layout=L,
               loudness=-14, clips={})
    if "plates" in ex and a.template == "flipbook": cfg["plates"] = {}
    for c in clips:
        if c["id"] not in ids: continue
        e = dict(src=os.path.relpath(c["src"], folder), **{"in": c["t"]}, dur=c["d"])
        if c["label"]: e["label"] = c["label"]
        if c.get("full"): e["kind"] = "full"
        cfg["clips"][c["id"]] = e
    json.dump(cfg, open(out, "w"), ensure_ascii=False, indent=1)
    sheet = pick.contact_sheet(clips, ids, base + "_pick.jpg")
    groups = {}
    for c in clips: groups.setdefault(c["group"], 0); groups[c["group"]] += 1
    md = [f"# 自动挑片：{a.template}", f"素材 {folder}", f"可用片段 {len(clips)} 段（" + "、".join(f"{pick.GROUP_NAME[k]} {v}" for k, v in groups.items()) + f"），用了 {len(ids)} 段",
          f"配置 {out}", f"候选图 {sheet}（每张左上角是 clip id）", ""]
    md += ["⚠ " + n for n in notes]
    ocr_bad = [os.path.basename(k) for k, v in scanned.items() if v.get("ocr_error")]
    if ocr_bad: md += [f"⚠ 字幕检测（OCR）没跑成，这些文件没做字幕检查，请人工看：{len(ocr_bad)} 个，例如 {ocr_bad[0]}"]
    md += ["", "## 布局"] + [f"- {k}: {json.dumps(v, ensure_ascii=False)}" for k, v in L.items()]
    md += ["", "## 片段", ""] + [f"- {c['id']}  {c['label'] or '-'}  {os.path.relpath(c['src'], folder)} @{c['t']}s {c['d']}s" for c in clips if c["id"] in ids]
    md += ["", "下一步：改 copy / brand / music（文案是示例里弦度的），不想要的卡在 layout 里换成别的 id，然后跑 prep。"]
    open(base + "_pick.md", "w").write("\n".join(md))
    print("\n".join(md[:6] + ["⚠ " + n for n in notes]))


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "new": step_new(sys.argv[2:]); sys.exit(0)
    if len(sys.argv) < 3: sys.exit(__doc__)
    cfg, mod = load(sys.argv[1]); st = sys.argv[2]
    if st == "music": step_music(cfg)
    elif st == "prep": step_prep(cfg, mod)
    elif st == "gen": step_gen(cfg, mod)
    elif st == "preview": step_gen(cfg, mod); step_render(cfg, False)
    elif st == "final": step_gen(cfg, mod); step_render(cfg, True)
    elif st == "all": step_prep(cfg, mod); step_gen(cfg, mod); step_render(cfg, False)
    else: sys.exit(__doc__)
