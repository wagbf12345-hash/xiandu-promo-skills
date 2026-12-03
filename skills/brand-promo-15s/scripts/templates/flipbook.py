"""Template "flipbook" (V1 翻页书 / 网格爆散): a 3D flip-book riffles faster and faster (quarter -> eighth -> sixteenth
notes) while the copy builds (0-drop) -> drop: the pile bursts into a wall + big counting number -> cards sort into
groups with count chips -> hero card carries into the full frame + line -> string + logo.

layout:
  pages:  6-16 clip ids, page 1 first; the LAST page stays on top and becomes a card of the wall (must be in a group)
  groups: 1-4 groups [{name, count?, clips[]}], together 12-30 clips (count = number on the chip, default len(clips))
  hero:   clip id in a group; becomes the full frame (landscape source -> opens to the full shot)
copy: intro{kick,line1,line2,body?,tags?}  stats{kick,num,line1,num2,line2}  hero{line1,line2,sub}
"""
import html, math, random
from lib.common import FONTS, DROP, TOTAL, r3, mk, plain, rgba, Sfx, hero_scene, end_card, timeline_script

NAME = "flipbook"
TITLE = "V1 翻页书 / 网格爆散"


def clips_used(L):
    ids = list(L["pages"])
    for g in L["groups"]: ids += g["clips"]
    return list(dict.fromkeys(ids + [L["hero"]]))


def validate(cfg):
    L = cfg["layout"]; err = []
    allc = sum([g["clips"] for g in L.get("groups", [])], [])
    if not 6 <= len(L.get("pages", [])) <= 16: err.append("layout.pages 需要 6–16 页")
    if not 1 <= len(L.get("groups", [])) <= 4: err.append("layout.groups 需要 1–4 组")
    if not 12 <= len(allc) <= 30: err.append("卡墙需要 12–30 张")
    if L.get("hero") not in allc: err.append("layout.hero 必须在某个 group 里")
    if L.get("pages") and L["pages"][-1] not in allc: err.append("最后一页必须也在某个 group 里（它会变成卡墙上的一张）")
    return err


def flips(G, nflip):
    """Riffle: up to 6 quarter notes from ~0.6 s, then the remaining flips accelerate (eighths -> sixteenths) and
    are squeezed so the last one starts by 4.2 s (the pile glides to centre at 4.39)."""
    q = G.between(0.55, 3.2)[:min(6, nflip)]
    p = (q[-1] - q[0]) / max(1, len(q) - 1) if len(q) > 1 else 0.5
    ts = [(t, r3(min(0.44, p * 0.9))) for t in q]
    rest = nflip - len(q)
    if rest > 0:
        e = math.ceil(rest * 0.55); s16 = rest - e
        offs, cur = [], p / 2
        for k in range(e): offs.append((cur, 0.28)); cur += p / 2
        cur -= p / 4
        for k in range(s16): offs.append((cur, 0.18)); cur += p / 4
        start, last = q[-1], offs[-1][0]
        k = min(1.0, (4.2 - start) / last) if last > 0 else 1.0
        ts += [(r3(start + o * k), r3(min(d, p * 0.57) if d > 0.2 else 0.18)) for o, d in offs]
    return ts[:nflip]


def times(G):
    T = {}
    T["unit"] = G.after(DROP, 2); T["small"] = G.after(DROP, 3)
    T["sort"] = G.after(DROP, 5); T["chip"] = G.after(DROP, 6)
    T["s2_end"] = G.snap(9.85, 9.6, 10.0)
    T["out"] = G.before(T["s2_end"]) if T["s2_end"] - G.before(T["s2_end"]) >= 0.4 else r3(T["s2_end"] - 0.5)
    T["s3_end"] = max(G.between(11.0, 11.4) or [11.3])
    return T


def build(ctx):
    P, G, C, L, K = ctx["P"], ctx["grid"], ctx["copy"], ctx["layout"], ctx["clips"]
    A, INK, MUTE, GR = P["accent"], P["ink"], P["mute"], P["ground"]
    T = times(G)
    S2_END, S3_END = T["s2_end"], T["s3_end"]
    S2D, S3D = r3(S2_END - DROP), r3(S3_END - S2_END)
    rel = lambda t: r3(t - DROP)
    H = ctx["hero"]; hero = L["hero"]
    HR = r3(min(0.5, (K[hero]["d"] - 0.06) / (S2D + S3D)))
    mark = html.escape(plain(P["name"])[:1])

    # ------------------------------------------------ s1 flip-book
    F = flips(G, len(L["pages"]) - 1)
    PAGES = L["pages"][:len(F) + 1]
    FLIP, FDUR = [t for t, d in F], [d for t, d in F]
    PW, PH = 496, 882
    SX, SY = 1250 - PW / 2, 540 - PH / 2
    FLIP_END = FLIP[-1] + FDUR[-1]
    tags = C["intro"].get("tags") or list(dict.fromkeys(K[c].get("label", "") for c in PAGES if K[c].get("label")))
    pages, js = [], []
    for i, c in enumerate(PAGES):
        st = 0 if i == 0 else FLIP[i - 1] - 0.02
        en = DROP if i == len(PAGES) - 1 else FLIP[i] + FDUR[i]
        lab = K[c].get("label", "")
        rate = r3(min(1.0, (K[c]["d"] - 0.06) / (en - st)))
        pages.append(f"""
        <div id="s1-p{i}" class="s1-pg" style="z-index:{100 - i}">
          <div id="s1-pf{i}" class="s1-face s1-front">
            <video id="s1-v{i}" class="clip s1-v" src="assets/v/{c}.mp4" data-start="{r3(st)}" data-duration="{r3(en - st)}" data-playback-rate="{rate}" data-track-index="{2 + i % 2}" muted playsinline></video>
            <div class="s1-fshade"></div>
            <div class="s1-lab" data-layout-ignore><i>{i + 1:02d}</i>{mk(lab)}</div>
            <div class="s1-mark" data-layout-ignore>{html.escape(P.get("en", ""))}</div>
          </div>
          <div id="s1-pb{i}" class="s1-face s1-back"><div class="s1-backin" data-layout-ignore><span>{mark}</span></div></div>
        </div>""")
    js.append('tl.fromTo("#s1-stack", {y: 140, rotationX: 28, rotationY: -22, opacity: 1}, {y: 0, rotationX: 6, rotationY: -14, opacity: 1, duration: 1.0, ease: "power4.out"}, 0);')
    js.append(f'tl.fromTo("#s1-stack", {{rotationY: -14}}, {{rotationY: -8, duration: {r3(FLIP_END - 1.0)}, ease: "none", immediateRender: false}}, 1.0);')
    for j in range(len(PAGES)):
        js.append(f'tl.set("#s1-p{j}", {{y: {j * 5}, z: {-j * 3}, rotationX: 0}}, 0);')
    for i, (t, d) in enumerate(zip(FLIP, FDUR)):
        js.append(f'tl.fromTo("#s1-p{i}", {{rotationX: 0}}, {{rotationX: 180, duration: {d}, ease: "power2.inOut"}}, {t});')
        js.append(f'tl.fromTo(["#s1-pf{i}", "#s1-pb{i}"], {{opacity: 1}}, {{opacity: 0, duration: {r3(d * 0.4)}, ease: "power1.in"}}, {r3(t + d * 0.6)});')
        nxt = FLIP[i + 1] + FDUR[i + 1] * 0.5 if i + 1 < len(FLIP) else 99
        sd = r3(min(0.2, d * 0.6, nxt - (t + d * 0.5) - 0.01))
        for j in range(i + 1, len(PAGES)):
            js.append(f'tl.to("#s1-p{j}", {{y: {(j - i - 1) * 5}, z: {-(j - i - 1) * 3}, duration: {sd}, ease: "power2.out"}}, {r3(t + d * 0.5)});')
    I = C["intro"]
    js.append('tl.set("#s1-kick", {opacity: 1}, 0);')
    js.append('tl.fromTo("#s1-l1", {opacity: 0, filter: "blur(8px)"}, {opacity: 1, filter: "blur(0px)", duration: 0.25, ease: "power2.out"}, 0.42);')
    b2, b3 = G.snap(1.1, 0.8, 1.4), G.snap(1.6, 1.3, 1.9)
    js.append(f'tl.fromTo("#s1-l2", {{opacity: 0, filter: "blur(8px)"}}, {{opacity: 1, filter: "blur(0px)", duration: 0.2, ease: "power2.out"}}, {b2});')
    js.append('tl.fromTo("#s1-body", {opacity: 0, filter: "blur(8px)"}, {opacity: 1, filter: "blur(0px)", duration: 0.2, ease: "power2.out"}, 1.1);')
    js.append(f'tl.fromTo("#s1-list", {{opacity: 0}}, {{opacity: 1, duration: 0.2, ease: "power2.out"}}, {b3});')
    tops = [(0 if i == 0 else FLIP[i - 1] + FDUR[i - 1] * 0.5, K[c].get("label")) for i, c in enumerate(PAGES)]
    tops = list({r3(max(t, b3)): lab for t, lab in tops}.items())
    kept = []
    for t, lab in tops:            # sixteenth-note flips are too fast for the word list: keep >= 0.12 s apart
        if not kept or t - kept[-1][0] >= 0.12: kept.append((t, lab))
    tops = kept
    for t, lab in tops:
        if lab in tags:
            js.append(f'tl.to(".s1-ins", {{color: "{MUTE}", duration: 0.06, ease: "none"}}, {t});')
            js.append(f'tl.to("#s1-w{tags.index(lab)}", {{color: "{A}", duration: 0.06, ease: "none"}}, {t});')
    js.append('tl.to(["#s1-kick", "#s1-l1", "#s1-l2", "#s1-body", "#s1-list"], {opacity: 0, filter: "blur(10px)", duration: 0.2, ease: "power2.in", stagger: 0.04}, 4.3);')
    js.append(f'tl.to("#s1-stack", {{x: {r3(960 - (SX + PW / 2))}, rotationX: 0, rotationY: 0, duration: {r3(DROP - 4.39 - 0.01)}, ease: "power3.inOut"}}, 4.39);')
    js.append(f'tl.to("#s1-bgw", {{opacity: 0.25, duration: 0.6, ease: "power2.inOut"}}, 4.36);')
    words = " · ".join(f'<span id="s1-w{j}" class="s1-ins">{mk(w)}</span>' for j, w in enumerate(tags))
    s1 = f"""<template>
  <style>{FONTS}
    #root {{ position: absolute; inset: 0; background: {GR}; overflow: hidden; }}
    #s1-bgw {{ position: absolute; inset: 0; opacity: 0.5; }}
    #s1-bg {{ position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; object-fit: cover; }}
    #s1-shade {{ position: absolute; inset: 0; background: linear-gradient(90deg, rgba(12,10,8,0.95) 0%, rgba(12,10,8,0.78) 45%, rgba(12,10,8,0.55) 100%); }}
    #s1-stage {{ position: absolute; inset: 0; perspective: 2400px; perspective-origin: 960px 540px; }}
    #s1-stack {{ position: absolute; left: {SX}px; top: {SY}px; width: {PW}px; height: {PH}px; transform-style: preserve-3d; }}
    .s1-pg {{ position: absolute; left: 0; top: 0; width: {PW}px; height: {PH}px; transform-style: preserve-3d; transform-origin: 50% 0%; }}
    .s1-face {{ position: absolute; inset: 0; border-radius: 18px; overflow: hidden; backface-visibility: hidden; -webkit-backface-visibility: hidden; }}
    .s1-front {{ background: #15110d; border: 1px solid rgba(255,255,255,0.22); box-shadow: 0 30px 70px rgba(0,0,0,0.55); }}
    .s1-v {{ position: absolute; left: 0; top: 0; width: {PW}px; height: {PH}px; object-fit: cover; }}
    .s1-fshade {{ position: absolute; inset: 0; background: linear-gradient(180deg, rgba(0,0,0,0) 66%, rgba(0,0,0,0.62) 100%); }}
    .s1-lab {{ position: absolute; left: 30px; bottom: 28px; color: {INK}; font-family: "XHei"; font-weight: 700; font-size: 30px; letter-spacing: 0.2em; }}
    .s1-lab i {{ font-style: normal; font-family: "Montserrat", sans-serif; font-weight: 600; font-size: 26px; color: {A}; letter-spacing: 0.1em; margin-right: 16px; }}
    .s1-mark {{ position: absolute; right: 30px; bottom: 31px; font-family: "Montserrat", sans-serif; font-weight: 600; font-size: 22px; color: rgba(242,235,224,0.65); letter-spacing: 0.14em; }}
    .s1-back {{ transform: rotateX(180deg); background: #17120d; border: 1px solid {rgba(A, 0.5)}; }}
    .s1-backin {{ position: absolute; inset: 18px; border-radius: 10px; border: 1px solid {rgba(A, 0.45)};
      background: repeating-linear-gradient(135deg, {rgba(A, 0.07)} 0 2px, rgba(0,0,0,0) 2px 14px); display: flex; align-items: center; justify-content: center; }}
    .s1-backin span {{ font-family: "XSong", "Montserrat", sans-serif; font-weight: 900; font-size: 190px; color: {A}; }}
    #s1-text {{ position: absolute; left: 150px; top: 230px; width: 760px; }}
    #s1-kick {{ font-family: "Montserrat", "XHei", sans-serif; font-weight: 600; font-size: 28px; letter-spacing: 0.42em; color: {A}; white-space: nowrap; }}
    #s1-kick b {{ font-family: "XHei"; font-weight: 700; letter-spacing: 0.3em; }}
    .s1-line {{ margin-top: 20px; font-family: "XSong"; font-weight: 900; font-size: 112px; line-height: 134px; color: {INK}; white-space: nowrap; }}
    .s1-line .hl {{ color: {A}; }}
    #s1-body {{ margin-top: 40px; font-family: "XHeiL"; font-weight: 400; font-size: 28px; line-height: 44px; letter-spacing: 0.04em; color: {INK}; white-space: nowrap; }}
    #s1-list {{ margin-top: 26px; font-family: "XHeiL"; font-weight: 400; font-size: 28px; letter-spacing: 0.06em; color: {MUTE}; white-space: nowrap; }}
    .s1-ins {{ color: {MUTE}; }}
  </style>
  <div id="root" data-composition-id="s1" data-width="1920" data-height="1080">
    <div id="s1-bgw"><video id="s1-bg" class="clip" src="assets/v/{ctx['plates']['intro']}" data-start="0" data-duration="{DROP}" data-playback-rate="0.5" data-track-index="0" muted playsinline></video></div>
    <div id="s1-shade"></div>
    <div id="s1-text" data-layout-allow-overflow>
      <div id="s1-kick">{mk(I.get("kick", ""))}</div>
      <div id="s1-l1" class="s1-line">{mk(I.get("line1", ""))}</div>
      <div id="s1-l2" class="s1-line">{mk(I.get("line2", ""))}</div>
      <div id="s1-body">{mk(I.get("body", ""))}</div>
      <div id="s1-list">{words}</div>
    </div>
    <div id="s1-stage" data-layout-allow-overflow data-layout-allow-overlap>
      <div id="s1-stack">{''.join(pages)}
      </div>
    </div>
  </div>
{timeline_script("s1", js)}
</template>
"""

    # ------------------------------------------------ s2 wall -> groups
    groups = L["groups"]
    SLOTS = [(c, gi) for gi, g in enumerate(groups) for c in g["clips"]]
    N = len(SLOTS)
    HERO = next(i for i, (c, g) in enumerate(SLOTS) if c == hero)
    TOP = next(i for i, (c, g) in enumerate(SLOTS) if c == PAGES[-1] and i != HERO) if \
        any(c == PAGES[-1] and i != HERO for i, (c, g) in enumerate(SLOTS)) else HERO
    COLS = 10 if N > 20 else math.ceil(N / 2)
    NR = math.ceil(N / COLS)
    CW = r3(min(150, (1920 - 160 - (COLS - 1) * 18) / COLS)); CH = r3(CW * 16 / 9)
    rng = random.Random(7)
    order = list(range(N)); rng.shuffle(order)
    wallpos = {slot: p for p, slot in enumerate(order)}
    GP = 18; x0 = (1920 - (COLS * CW + (COLS - 1) * GP)) / 2; y0 = (1080 - (NR * CH + (NR - 1) * GP)) / 2
    wall = {s: (x0 + (wallpos[s] % COLS) * (CW + GP), y0 + (wallpos[s] // COLS) * (CH + GP)) for s in range(N)}
    SC = 0.72; w, h, g = CW * SC, CH * SC, 10
    gdef = []
    for gr in groups:
        n_ = len(gr["clips"]); rr = min(3, n_); gdef.append((math.ceil(n_ / rr), rr))
    gw = [c * w + (c - 1) * g for c, rr in gdef]
    gap = 70; gx = (1920 - (sum(gw) + (len(gdef) - 1) * gap)) / 2
    bottom = 896; gorg = []
    for (c, rr), wd in zip(gdef, gw):
        gorg.append((gx, bottom - (rr * h + (rr - 1) * g))); gx += wd + gap
    filled = [0] * len(groups); sortpos = {}
    for s, (c, grp) in enumerate(SLOTS):
        k = filled[grp]; filled[grp] += 1; cols = gdef[grp][0]
        X = gorg[grp][0] + (k % cols) * (w + g); Y = gorg[grp][1] + (k // cols) * (h + g)
        sortpos[s] = (X - (CW - w) / 2, Y - (CH - h) / 2)
    chipx = [gorg[i][0] + gw[i] / 2 for i in range(len(groups))]
    PILE = (960 - CW / 2, 540 - CH / 2); PS = PH / CH
    T_SORT, T_CHIP, T_OUT = rel(T["sort"]), rel(T["chip"]), rel(T["out"])
    def crate(s):
        c = SLOTS[s][0]
        return HR if s == HERO else r3(min(0.5, (K[c]["d"] - 0.05) / S2D))
    dom = [s for s in range(N) if s != TOP] + [TOP]
    cards = []
    for s in dom:
        c, grp = SLOTS[s]
        ms = f' data-media-start="{r3(min(K[c]["d"] - 0.1, (DROP - 4.2) * 0.5))}"' if s == TOP and TOP != HERO else ""
        cards.append(f"""
          <div id="s2-c{s}" class="s2-c"><video id="s2-v{s}" class="clip s2-v" src="assets/v/{c}.mp4" data-start="0" data-duration="{S2D}"{ms} data-playback-rate="{crate(s)}" data-track-index="{1 + s % 3}" muted playsinline></video><div id="s2-r{s}" class="s2-rim"></div></div>""")
    js = []
    cx, cy = 960, 540
    dist = {s: ((wall[s][0] + CW / 2 - cx) ** 2 + (wall[s][1] + CH / 2 - cy) ** 2) ** 0.5 for s in range(N)}
    md = max(dist.values())
    for s in range(N):
        d0 = 0.03 + 0.16 * dist[s] / md if s != TOP else 0.2
        rz = rng.uniform(-28, 28); ry = rng.uniform(-40, 40)
        js.append(f'tl.fromTo("#s2-c{s}", {{x: {r3(PILE[0])}, y: {r3(PILE[1])}, scale: {r3(PS)}, rotation: 0, rotationY: 0}}, {{x: {r3(wall[s][0])}, y: {r3(wall[s][1])}, scale: 1, duration: 1.05, ease: "expo.out"}}, {r3(d0)});')
        js.append(f'tl.fromTo("#s2-c{s}", {{rotation: 0, rotationY: 0}}, {{rotation: {r3(rz)}, rotationY: {r3(ry)}, duration: 0.22, ease: "power2.out", immediateRender: false}}, {r3(d0)});')
        js.append(f'tl.to("#s2-c{s}", {{rotation: 0, rotationY: 0, duration: 0.85, ease: "expo.out"}}, {r3(d0 + 0.22)});')
    js.append('tl.fromTo("#s2-plane", {rotationX: 0, rotationY: 0, z: 0}, {rotationX: 13, rotationY: -15, z: -140, duration: 1.3, ease: "power3.out"}, 0);')
    js.append(f'tl.to("#s2-plane", {{rotationY: -9, rotationX: 10, duration: {r3(T_SORT - 1.3)}, ease: "none"}}, 1.3);')
    S = C["stats"]
    js.append('tl.fromTo("#s2-dim", {opacity: 0}, {opacity: 1, duration: 0.5, ease: "power2.out"}, 0.35);')
    js.append('tl.fromTo("#s2-head", {opacity: 0, filter: "blur(10px)"}, {opacity: 1, filter: "blur(0px)", duration: 0.2, ease: "power2.out"}, 0.3);')
    if S.get("num") is not None and str(S["num"]).isdigit():
        js.append(f'tl.fromTo(C, {{v: 0}}, {{v: {int(S["num"])}, duration: 1.0, ease: "expo.out", onUpdate: () => {{ num.textContent = String(Math.round(C.v)); }}}}, 0.3);')
    js.append(f'tl.fromTo("#s2-unit", {{opacity: 0, filter: "blur(8px)"}}, {{opacity: 1, filter: "blur(0px)", duration: 0.18, ease: "power2.out"}}, {rel(T["unit"])});')
    js.append(f'tl.fromTo("#s2-small", {{opacity: 0, filter: "blur(8px)"}}, {{opacity: 1, filter: "blur(0px)", duration: 0.18, ease: "power2.out"}}, {rel(T["small"])});')
    js.append(f'tl.to("#s2-plane", {{rotationX: 0, rotationY: 0, z: 0, duration: 0.8, ease: "power2.inOut"}}, {T_SORT});')
    js.append(f'tl.to("#s2-dim", {{opacity: 0, duration: 0.5, ease: "power2.inOut"}}, {T_SORT});')
    js.append(f'tl.to("#s2-kick", {{opacity: 0, filter: "blur(8px)", duration: 0.18, ease: "power2.in"}}, {T_SORT});')
    js.append(f'tl.to("#s2-head", {{y: -378, scale: 0.6, duration: 0.8, ease: "power2.inOut"}}, {T_SORT});')
    for i, s in enumerate(sorted(range(N), key=lambda s: sortpos[s][0])):
        js.append(f'tl.to("#s2-c{s}", {{x: {r3(sortpos[s][0])}, y: {r3(sortpos[s][1])}, scale: 0.72, duration: 0.78, ease: "power3.inOut"}}, {r3(T_SORT + i * 0.008)});')
    js.append(f'tl.fromTo(".s2-chip", {{opacity: 0, filter: "blur(6px)"}}, {{opacity: 1, filter: "blur(0px)", duration: 0.2, ease: "power2.out", stagger: 0.08}}, {T_CHIP});')
    hx = H["x"] + H["w"] / 2 - CW / 2; hy = 540 - CH / 2; hs = 1080 / CH
    js.append(f'tl.to(["#s2-head", ".s2-chip"], {{opacity: 0, filter: "blur(10px)", duration: 0.2, ease: "power2.in", stagger: 0.04}}, {T_OUT});')
    for s in sorted(range(N), key=lambda s: -abs(sortpos[s][0] - sortpos[HERO][0])):
        if s == HERO: continue
        dd = abs(sortpos[s][0] - sortpos[HERO][0]) / 1500
        js.append(f'tl.to("#s2-c{s}", {{z: -700, rotationX: 24, opacity: 0, duration: 0.45, ease: "power3.in"}}, {r3(T_OUT + 0.12 * (1 - dd))});')
    js.append(f'tl.to("#s2-c{HERO}", {{x: {r3(hx)}, y: {r3(hy)}, scale: {r3(hs)}, duration: {r3(S2D - T_OUT - 0.04)}, ease: "power3.inOut"}}, {T_OUT});')
    js.append(f'tl.to(["#s2-c{HERO}", "#s2-r{HERO}"], {{borderRadius: 0, duration: {r3(min(0.4, S2D - T_OUT - 0.05))}, ease: "power2.in"}}, {T_OUT});')
    js.append(f'tl.to("#s2-r{HERO}", {{opacity: 0, duration: 0.3, ease: "power2.in"}}, {r3(T_OUT + 0.1)});')
    js.append(f'tl.to("#s2-bgw", {{opacity: 0, duration: 0.45, ease: "power2.in"}}, {T_OUT});')
    chips = "".join(f'<div id="s2-chip{i}" class="s2-chip" style="left:{r3(chipx[i] - 200)}px"><b>{html.escape(str(gr.get("count", len(gr["clips"]))))}</b>{mk(gr.get("name", ""))}</div>'
                    for i, gr in enumerate(groups))
    small = (f'{html.escape(str(S["num2"]))} ' if S.get("num2") not in (None, "") else "") + mk(S.get("line2", ""))
    s2 = f"""<template>
  <style>{FONTS}
    #root {{ position: absolute; inset: 0; background: {GR}; overflow: hidden; }}
    #s2-bgw {{ position: absolute; inset: 0; opacity: 0.32; }}
    #s2-bg {{ position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; object-fit: cover; }}
    #s2-wall {{ position: absolute; inset: 0; perspective: 2200px; perspective-origin: 960px 540px; }}
    #s2-plane {{ position: absolute; inset: 0; transform-style: preserve-3d; }}
    .s2-c {{ position: absolute; left: 0; top: 0; width: {CW}px; height: {CH}px; border-radius: 6px; overflow: hidden; background: #15110d; box-shadow: 0 14px 30px rgba(0,0,0,0.5); }}
    .s2-v {{ position: absolute; left: 0; top: 0; width: {CW}px; height: {CH}px; object-fit: cover; }}
    .s2-rim {{ position: absolute; inset: 0; border-radius: 6px; border: 1px solid rgba(255,255,255,0.24); }}
    #s2-dim {{ position: absolute; inset: 0; background: radial-gradient(ellipse 820px 300px at 960px 560px, rgba(12,10,8,0.96), rgba(12,10,8,0.82) 55%, rgba(12,10,8,0.35)); opacity: 0; }}
    #s2-head {{ position: absolute; left: 0; width: 1920px; top: 380px; text-align: center; }}
    #s2-kick {{ font-family: "XHei"; font-weight: 700; font-size: 30px; letter-spacing: 0.4em; color: {A}; }}
    #s2-row {{ margin-top: 6px; white-space: nowrap; }}
    #s2-num {{ display: inline-block; min-width: 260px; text-align: right; font-family: "Montserrat", sans-serif; font-weight: 600; font-size: 230px; line-height: 250px; color: {A}; vertical-align: bottom; }}
    #s2-unit {{ display: inline-block; margin-left: 26px; font-family: "XSong"; font-weight: 900; font-size: 96px; line-height: 120px; color: {INK}; vertical-align: bottom; padding-bottom: 26px; text-align: left; }}
    #s2-unit .hl {{ color: {A}; }}
    #s2-small {{ display: block; font-family: "XHeiL"; font-weight: 400; font-size: 48px; line-height: 60px; letter-spacing: 0.2em; color: {MUTE}; }}
    .s2-chip {{ position: absolute; top: 916px; width: 400px; text-align: center; font-family: "XHei"; font-weight: 700; font-size: 30px; letter-spacing: 0.12em; color: {INK}; white-space: nowrap; }}
    .s2-chip b {{ font-family: "Montserrat", sans-serif; font-weight: 600; font-size: 40px; color: {A}; margin-right: 12px; }}
  </style>
  <div id="root" data-composition-id="s2" data-width="1920" data-height="1080">
    <div id="s2-bgw"><video id="s2-bg" class="clip" src="assets/v/{ctx['plates']['wall']}" data-start="0" data-duration="{S2D}" data-playback-rate="0.5" data-track-index="0" muted playsinline></video></div>
    <div id="s2-wall" data-layout-allow-overflow data-layout-allow-overlap>
      <div id="s2-plane">{''.join(cards)}
      </div>
    </div>
    <div id="s2-dim"></div>
    <div id="s2-head" data-layout-allow-overflow>
      <div id="s2-kick">{mk(S.get("kick", ""))}</div>
      <div id="s2-row"><span id="s2-num">{mk(S.get("num", ""))}</span><span id="s2-unit">{mk(S.get("line1", ""))}<span id="s2-small">{small}</span></span></div>
    </div>
    {chips}
  </div>
  <script>
    (function () {{
      const tl = gsap.timeline({{ paused: true }});
      const num = document.getElementById("s2-num");
      const C = {{ v: 0 }};
      {chr(10).join('      ' + l for l in js).strip()}
      window.__timelines["s2"] = tl;
    }})();
  </script>
</template>
"""
    s3 = hero_scene("s3", P, C.get("hero", {}), dict(clip=hero, world=H.get("world"), x=H["x"], w=H["w"]), S3D, r3(S2D * HR), HR)
    s4 = end_card("s4", P, r3(TOTAL - S3_END), ctx["plates"]["end"])

    fx = Sfx(ctx.get("sfx_gain", 1.0))
    fx.hit("fx-arrive", "whoosh.mp3", 0.3, 0.45)
    for i, (t, d) in enumerate(zip(FLIP, FDUR)):
        f = ("sfx_001.mp3", "sfx_004.mp3")[i % 2]
        v = 0.75 if d > 0.3 else (0.55 if d > 0.2 else 0.42)
        fx.hit(f"fx-flip{i}", f, t + d * 0.5, v, dur=0.6)
    fx.hit("fx-riser", "sfx_010.mp3", DROP, 0.4, dur=3.1, fo=0.06)
    fx.hit("fx-boom", "sfx_007.mp3", DROP, 0.85, dur=3.2, fo=1.0)
    fx.hit("fx-burst", "sfx_008.mp3", DROP + 0.12, 0.6)
    fx.hit("fx-rattle", "sfx_002.mp3", DROP + 0.25, 0.32, dur=1.0, ms=0.3, fo=0.45)
    fx.hit("fx-sort", "whoosh.mp3", T["sort"] + 0.39, 0.42)
    fx.hit("fx-deal1", "sfx_003.mp3", T["sort"] + 0.78, 0.6)
    fx.hit("fx-deal2", "sfx_003.mp3", T["sort"] + 0.86, 0.4)
    fx.hit("fx-swell", "whoosh-cinematic.mp3", S2_END, 0.5, dur=3.3, fo=0.6)
    fx.hit("fx-out", "sfx_008.mp3", T["out"] + 0.3, 0.35)
    hosts = [("s1", 0, DROP), ("s2", DROP, S2_END), ("s3", S2_END, S3_END), ("s4", S3_END, TOTAL)]
    return dict(comps={"s1": s1, "s2": s2, "s3": s3, "s4": s4}, hosts=hosts, sfx=fx.html(),
                times=dict(T, flips=FLIP, pages=len(PAGES)))
