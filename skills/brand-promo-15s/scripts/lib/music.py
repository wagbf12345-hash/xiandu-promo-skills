"""Music: analyse a track with the hyperframes CLI (beats, downbeats, envelope, sections), rank 15 s windows whose
drop lands at +5.0 s, cut the chosen window. No numpy needed."""
import json, os, subprocess
from .media import ff

HF = ["npx", "--yes", "hyperframes@0.8.225"]
WIN, DROP_AT = 15.0, 5.0


def _sig(src):
    st = os.stat(src); return f"{os.path.abspath(src)}|{st.st_size}|{int(st.st_mtime)}"


def _duration(src):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src],
                       capture_output=True, text=True)
    try: return float(r.stdout.strip())
    except ValueError: return 0.0


def analyse(src, work):
    """Beats + audio analysis of the full track. Cached per source file; a changed or different source re-analyses."""
    os.makedirs(work, exist_ok=True)
    full = os.path.join(work, "full.m4a")
    sigf = os.path.join(work, "src.sig")
    if not os.path.exists(sigf) or open(sigf).read() != _sig(src):
        dur = _duration(src)
        if dur < 60:   # check before touching the cache, so a bad file does not wipe a good analysis
            raise RuntimeError(f"BGM 只有 {dur:.1f} 秒（{os.path.basename(src)}），节拍检测需要完整曲目（至少 60 秒）。"
                               "请换成完整的歌，15 秒的截取不能用来分析。")
        for f in ("full.m4a", "beats.json", "audio.json", "src.sig"):
            if os.path.exists(os.path.join(work, f)): os.remove(os.path.join(work, f))
        ff(["-i", src, "-vn", "-ac", "2", "-ar", "44100", "-c:a", "aac", "-b:a", "192k", full])
        open(sigf, "w").write(_sig(src))
    bj, aj = os.path.join(work, "beats.json"), os.path.join(work, "audio.json")
    if not os.path.exists(bj):
        r = subprocess.run(HF + ["beats", full, "--json"], capture_output=True, text=True, cwd=work)
        if r.returncode: raise RuntimeError("hyperframes beats failed: " + r.stderr[-500:])
        open(bj, "w").write(r.stdout)
    if not os.path.exists(aj):
        r = subprocess.run(HF + ["audio", full, "--only", "loudness,envelope,sections,bpm,downbeats", "--json"],
                           capture_output=True, text=True, cwd=work)
        if r.returncode: raise RuntimeError("hyperframes audio failed: " + r.stderr[-500:])
        open(aj, "w").write(r.stdout)
    return json.load(open(bj)), json.load(open(aj))["items"][0]


def candidates(beats, audio, n=4):
    """Rank downbeats as drop points: loudness rise (2 s after vs 3 s before) + sustain, bonus on section starts.
    Windows run drop-5 .. drop+10. Rejects windows that fade away at the end (outros)."""
    env = audio["envelope"]["values"]; hop = audio["envelope"]["hopMs"] / 1000
    dur = audio["duration"]; starts = [s["start"] for s in audio["sections"]["spans"]]
    def mean(a, b):
        v = env[max(0, int(a / hop)):max(1, int(b / hop))]; return sum(v) / max(1, len(v))
    rows = []
    for d in audio["downbeats"]["times"]:
        if d < DROP_AT + 0.5 or d > dur - (WIN - DROP_AT) - 0.5: continue
        pre, post, sus, end = mean(d - 3, d - 0.1), mean(d, d + 2), mean(d + 2, d + 10), mean(d + 8, d + 10)
        sc = (post - pre) + 0.25 * (sus - pre) + (1.5 if min(abs(d - s) for s in starts) < 0.6 else 0)
        if end < post - 6: sc -= 6           # outro: energy dies inside the window
        rows.append(dict(drop=d, frm=round(d - DROP_AT, 3), rise=round(post - pre, 1), sustain=round(sus, 1), score=round(sc, 2)))
    rows.sort(key=lambda r: -r["score"]); out = []
    for r in rows:
        if all(abs(r["drop"] - p["drop"]) > 15 for p in out): out.append(r)
        if len(out) == n: break
    bt = beats["beatTimes"]
    for r in out:
        lb = [b - r["frm"] for b in bt if r["frm"] <= b < r["frm"] + WIN]
        iv = [lb[i + 1] - lb[i] for i in range(len(lb) - 1)]
        r["bpm"] = round(60 / (sum(iv) / len(iv)), 1) if iv else None
    return out


def window(beats, audio, frm, work, align=True):
    """Cut 15 s so the beat nearest +5 s lands exactly on 5.0 (the start is nudged by that beat's error).
    Returns (m4a path, grid) with beats / downbeats relative to the cut."""
    bt = beats["beatTimes"]
    if align:     # templates with a drop at +5 s: nudge the start so that beat lands exactly on 5.0
        near = min(bt, key=lambda b: abs(b - (frm + DROP_AT)))
        if abs(near - (frm + DROP_AT)) > 0.15:
            raise ValueError(f"window from {frm}: no beat near +5.0 s; pick a window whose drop lands at +5 s")
        frm = round(near - DROP_AT, 3)
    out = os.path.join(work, f"win_{frm:.3f}.m4a")
    ff(["-ss", str(frm), "-t", str(WIN), "-i", os.path.join(work, "full.m4a"), "-af",
        f"afade=t=in:d=0.04,afade=t=out:st={WIN - 0.6}:d=0.6", "-c:a", "aac", "-b:a", "192k", out])
    kb = [round(b - frm, 3) for b in bt if frm - 0.01 <= b < frm + WIN]
    db = [round(b - frm, 3) for b in audio["downbeats"]["times"] if frm <= b < frm + WIN]
    return out, dict(beats=kb, downbeats=db, drop=DROP_AT, frm=frm)
