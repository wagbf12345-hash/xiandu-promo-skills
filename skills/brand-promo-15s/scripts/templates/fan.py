"""Template "fan" (V3 魔术扇 / 卡墙): magician fan of cards (0-drop) -> drop: card wall by group + stats ->
hero card to full frame + line -> string + logo end card.

layout:
  fan:    7-11 clip ids, fanned left->right; the last one is the top card on frame 0. Each clip's "label" shows on the card
          and lights up in the intro tag list.
  groups: 1-4 groups [{name, cols, clips[]}], together up to ~30 clips; the hero must be in one of them.
  hero:   clip id that becomes the full frame.
copy: intro{kick,line1,line2,body,tags?}  stats{kick,num,line1,num2,line2}  hero{line1,line2,sub}
"""
import math
from lib.common import FONTS, DROP, TOTAL, F1, r3, mk, Sfx, hero_scene, end_card, timeline_script

NAME = "fan"
TITLE = "V3 魔术扇 / 卡墙"


def clips_used(L):
    ids = list(L["fan"])
    for g in L["groups"]: ids += g["clips"]
    return list(dict.fromkeys(ids + [L["hero"]]))


def validate(cfg):
    L = cfg["layout"]; err = []
    if not 5 <= len(L.get("fan", [])) <= 12: err.append("layout.fan 需要 5–12 张")
    if not 1 <= len(L.get("groups", [])) <= 4: err.append("layout.groups 需要 1–4 组")
    if L.get("hero") not in sum([g["clips"] for g in L.get("groups", [])], []): err.append("layout.hero 必须在某个 group 里")
    if sum(len(g["clips"]) for g in L.get("groups", [])) > 36: err.append("卡墙最多 36 张")
    return err


def times(G):
    """Every scene boundary / cue snapped to the music."""
    T = {}
    T["open"] = G.snap(1.0, 0.6, 1.4)
    T["pops"] = G.between(T["open"] + 0.4, 3.95)
    T["close"] = r3(DROP - 0.85)
    T["move"] = G.before(DROP - 0.3) if G.before(DROP - 0.3) > T["close"] + 0.15 else r3(DROP - 0.5)
    T["land"] = [DROP, G.after(DROP, 1), G.after(DROP, 2)]
    T["stats"] = G.snap(6.5, 6.1, 6.9)
    T["out"] = G.snap(8.45, 8.0, 8.8)
    T["s2_end"] = G.snap(9.6, 9.3, 9.9)
    T["s3_end"] = max([b for b in G.between(10.9, 11.4)] or [11.1])
    return T


def build(ctx):
    P, G, C, L, K = ctx["P"], ctx["grid"], ctx["copy"], ctx["layout"], ctx["clips"]
    A, INK, MUTE, GR = P["accent"], P["ink"], P["mute"], P["ground"]
    T = times(G)
    S2_END, S3_END = T["s2_end"], T["s3_end"]
    S2D, S3D = r3(S2_END - DROP), r3(S3_END - S2_END)
    rel = lambda t: r3(t - DROP)
    rate = lambda c, span, cap: r3(min(cap, (K[c]["d"] - 0.06) / span))
    hero = L["hero"]; H = ctx["hero"]
    HR = r3(min(0.45, (K[hero]["d"] - 0.06) / (S2D + S3D)))

    # ------------------------------------------------ s1 fan
    FAN = L["fan"]; n = len(FAN)
    FW, FH, FCX, FTOP, SPREAD = 300, 533, 1290, 250, 11 if n <= 9 else 9
    ANG = [r3((i - (n - 1) / 2) * SPREAD) for i in range(n)]
    tags = C["intro"].get("tags") or list(dict.fromkeys(K[c].get("label", "") for c in FAN if K[c].get("label")))
    pops = list(zip(T["pops"][:n - 2], range(1, n - 1)))
    cards, js = [], []
    for i, c in enumerate(FAN):
        lab = K[c].get("label", "")
        cards.append(f"""
        <div id="s1-c{i}" class="s1-c" style="z-index:{i + 1}">
          <video id="s1-v{i}" class="clip s1-v" src="assets/v/{c}.mp4" data-start="0" data-duration="{DROP}" data-playback-rate="{rate(c, DROP, 0.55)}" data-track-index="{2 + i % 3}" muted playsinline></video>
          <div class="s1-fshade"></div>
          {f'<div class="s1-lab" data-layout-ignore>{mk(lab)}</div>' if lab else ''}
        </div>""")
        js.append(f'tl.set("#s1-c{i}", {{rotation: {r3(ANG[i] * 0.08)}, transformOrigin: "50% 135%"}}, 0);')
    js.append('tl.fromTo("#s1-fan", {y: 120, rotation: -6}, {y: 0, rotation: 0, duration: 0.9, ease: "power4.out"}, 0);')
    for i in range(n):
        js.append(f'tl.to("#s1-c{i}", {{rotation: {ANG[i]}, duration: 0.55, ease: "power3.out"}}, {r3(T["open"] + 0.025 * i)});')
    for t, i in pops:
        js.append(f'tl.to("#s1-c{i}", {{y: -60, duration: 0.16, ease: "power2.out"}}, {t});')
        js.append(f'tl.to("#s1-c{i}", {{y: 0, duration: 0.22, ease: "power2.inOut"}}, {r3(t + 0.2)});')
        lab = K[FAN[i]].get("label")
        if lab in tags:
            js.append(f'tl.to(".s1-ins", {{color: "{MUTE}", duration: 0.06, ease: "none"}}, {t});')
            js.append(f'tl.to("#s1-w{tags.index(lab)}", {{color: "{A}", duration: 0.06, ease: "none"}}, {t});')
    js.append('tl.set("#s1-kick", {opacity: 1}, 0);')
    js.append('tl.fromTo("#s1-l1", {opacity: 0, filter: "blur(8px)"}, {opacity: 1, filter: "blur(0px)", duration: 0.25, ease: "power2.out"}, 0.42);')
    js.append(f'tl.fromTo("#s1-l2", {{opacity: 0, filter: "blur(8px)"}}, {{opacity: 1, filter: "blur(0px)", duration: 0.2, ease: "power2.out"}}, {T["open"]});')
    js.append('tl.fromTo("#s1-body", {opacity: 0, filter: "blur(8px)"}, {opacity: 1, filter: "blur(0px)", duration: 0.2, ease: "power2.out"}, 1.1);')
    js.append('tl.fromTo("#s1-list", {opacity: 0}, {opacity: 1, duration: 0.2, ease: "power2.out"}, 1.1);')
    js.append('tl.to(["#s1-kick", "#s1-l1", "#s1-l2", "#s1-body", "#s1-list"], {opacity: 0, filter: "blur(10px)", duration: 0.2, ease: "power2.in", stagger: 0.04}, 4.3);')
    for i in range(n):
        js.append(f'tl.to("#s1-c{i}", {{rotation: 0, duration: 0.3, ease: "power3.in"}}, {r3(T["close"] + 0.02 * (n - 1 - i))});')
    js.append(f'tl.to("#s1-fan", {{x: {960 - FCX}, y: {r3(540 - (FTOP + FH / 2))}, duration: {r3(DROP - T["move"])}, ease: "power3.inOut"}}, {T["move"]});')
    js.append(f'tl.fromTo("#s1-flash", {{opacity: 0}}, {{opacity: 1, duration: 0.12, ease: "power2.in"}}, {r3(DROP - 0.12)});')
    words = " · ".join(f'<span id="s1-w{j}" class="s1-ins">{mk(w)}</span>' for j, w in enumerate(tags))
    I = C["intro"]
    s1 = f"""<template>
  <style>{FONTS}
    #root {{ position: absolute; inset: 0; background: {GR}; overflow: hidden; }}
    #s1-bg {{ position: absolute; inset: 0; background: radial-gradient(ellipse at 67% 55%, {P.get("glow", "#2c2015")} 0%, {GR} 68%); }}
    #s1-fan {{ position: absolute; left: {FCX - FW / 2}px; top: {FTOP}px; width: {FW}px; height: {FH}px; }}
    .s1-c {{ position: absolute; left: 0; top: 0; width: {FW}px; height: {FH}px; border-radius: 16px; overflow: hidden; background: #15110d;
      border: 1px solid rgba(255,255,255,0.24); box-shadow: -10px 16px 40px rgba(0,0,0,0.55); }}
    .s1-v {{ position: absolute; left: 0; top: 0; width: {FW}px; height: {FH}px; object-fit: cover; }}
    .s1-fshade {{ position: absolute; inset: 0; background: linear-gradient(180deg, rgba(0,0,0,0) 70%, rgba(0,0,0,0.6) 100%); }}
    .s1-lab {{ position: absolute; left: 22px; bottom: 20px; color: {INK}; font-family: "XHei"; font-weight: 700; font-size: 26px; letter-spacing: 0.2em; }}
    #s1-text {{ position: absolute; left: 150px; top: 230px; width: 720px; }}
    #s1-kick {{ font-family: "Montserrat", "XHei", sans-serif; font-weight: 600; font-size: 28px; letter-spacing: 0.42em; color: {A}; opacity: 1; white-space: nowrap; }}
    #s1-kick b {{ font-family: "XHei"; font-weight: 700; letter-spacing: 0.3em; }}
    .s1-line {{ margin-top: 20px; font-family: "XSong"; font-weight: 900; font-size: 112px; line-height: 134px; color: {INK}; white-space: nowrap; text-shadow: 0 6px 30px rgba(0,0,0,0.7); }}
    .s1-line .hl {{ color: {A}; }}
    #s1-body {{ margin-top: 40px; font-family: "XHeiL"; font-weight: 400; font-size: 30px; line-height: 46px; letter-spacing: 0.05em; color: {INK}; white-space: nowrap; }}
    #s1-list {{ margin-top: 26px; font-family: "XHeiL"; font-weight: 400; font-size: 28px; letter-spacing: 0.06em; color: {MUTE}; white-space: nowrap; }}
    .s1-ins {{ color: {MUTE}; }}
    #s1-flash {{ position: absolute; inset: 0; background: #f6ead6; opacity: 0; }}
  </style>
  <div id="root" data-composition-id="s1" data-width="1920" data-height="1080">
    <div id="s1-bg"></div>
    <div id="s1-fan" data-layout-allow-overflow data-layout-allow-overlap>{''.join(cards)}
    </div>
    <div id="s1-text" data-layout-allow-overflow>
      <div id="s1-kick">{mk(I.get("kick", ""))}</div>
      <div id="s1-l1" class="s1-line">{mk(I.get("line1", ""))}</div>
      <div id="s1-l2" class="s1-line">{mk(I.get("line2", ""))}</div>
      <div id="s1-body">{mk(I.get("body", ""))}</div>
      <div id="s1-list">{words}</div>
    </div>
    <div id="s1-flash"></div>
  </div>
{timeline_script("s1", js)}
</template>
"""

    # ------------------------------------------------ s2 wall
    groups = L["groups"]
    CG, GG = 12, 56
    def split(g):   # cards per row: explicit "rows": [3, 2, 2] or fill rows of "cols"
        if g.get("rows"): return list(g["rows"])
        n, c = len(g["clips"]), g["cols"]; return [c] * (n // c) + ([n % c] if n % c else [])
    rows = [len(split(g)) for g in groups]
    ncol = sum(g["cols"] for g in groups)
    cw_w = (1620 - (ncol - len(groups)) * CG - (len(groups) - 1) * GG) / ncol
    cw_h = (860 - (max(rows) - 1) * CG) / max(rows) * 9 / 16
    CW = r3(min(cw_w, cw_h, 220)); CH = r3(CW * 16 / 9)
    wall_w = ncol * CW + (ncol - len(groups)) * CG + (len(groups) - 1) * GG
    wall_h = max(rows) * CH + (max(rows) - 1) * CG
    WX0, WY0 = r3((1920 - wall_w) / 2), r3(max(140, (1080 - wall_h) / 2 + 30))
    HW = r3(1080 * 9 / 16); HX = H["x"]
    slots, labs, x = [], [], WX0
    for gi, g in enumerate(groups):
        cols, cs = g["cols"], g["clips"]; w = cols * CW + (cols - 1) * CG
        labs.append(f'<div id="s2-g{gi}" class="s2-g" style="left:{r3(x)}px; top:{r3(WY0 - 54)}px; width:{r3(w)}px"><i>{gi + 1:02d}</i>{mk(g.get("name", ""))}</div>')
        k = 0
        for r, inrow in enumerate(split(g)):
            off = (cols - inrow) * (CW + CG) / 2
            for col in range(inrow):
                if k < len(cs): slots.append((cs[k], gi, r3(x + off + col * (CW + CG)), r3(WY0 + r * (CH + CG))))
                k += 1
        x += w + GG
    T_IN = [rel(t) for t in T["land"]]; T_OUT = rel(T["out"])
    cards, js = [], []
    hero_done = False
    for n_, (c, gi, cx, cy) in enumerate(slots):
        is_hero = c == hero and not hero_done
        hero_done = hero_done or is_hero
        r = HR if is_hero else rate(c, S2D, 0.5)
        cards.append(f"""
        <div id="s2-c{n_}" class="s2-c{' s2-hero' if is_hero else ''}" style="left:{cx}px; top:{cy}px"><video id="s2-v{n_}" class="clip s2-v" src="assets/v/{c}.mp4" data-start="0" data-duration="{S2D}" data-playback-rate="{r}" data-track-index="{2 + n_ % 4}" muted playsinline></video></div>""")
        dx, dy = r3(960 - (cx + CW / 2)), r3(540 - (cy + CH / 2))
        t0 = r3(T_IN[min(gi, 2)] + 0.018 * n_)
        js.append(f'tl.fromTo("#s2-c{n_}", {{x: {dx}, y: {dy}, scale: {r3(300 / CW)}, rotation: {r3((n_ % 5 - 2) * 4)}}}, {{x: 0, y: 0, scale: 1, rotation: 0, duration: 0.55, ease: "expo.out"}}, {t0});')
        if is_hero:
            sc = r3(1080 / CH)
            tx = r3(HX + HW / 2 - (cx + CW / 2)); ty = r3(540 - (cy + CH / 2))
            js.append(f'tl.to("#s2-c{n_}", {{x: {tx}, y: {ty}, scale: {sc}, borderRadius: 0, duration: {r3(S2D - T_OUT - 0.04)}, ease: "power3.inOut"}}, {T_OUT});')
        else:
            js.append(f'tl.to("#s2-c{n_}", {{opacity: 0.0, scale: 0.9, duration: 0.6, ease: "power2.in"}}, {r3(T_OUT + 0.01 * n_)});')
    for gi in range(len(groups)):
        js.append(f'tl.fromTo("#s2-g{gi}", {{opacity: 0, y: 12}}, {{opacity: 1, y: 0, duration: 0.25, ease: "power2.out"}}, {r3(T_IN[min(gi, 2)] + 0.3)});')
    js.append(f'tl.to(".s2-g", {{opacity: 0, duration: 0.3, ease: "power2.in"}}, {T_OUT});')
    js.append('tl.fromTo("#s2-flash", {opacity: 1}, {opacity: 0, duration: 0.35, ease: "power2.out"}, 0);')
    S = C["stats"]; ts = rel(T["stats"])
    js.append(f'tl.fromTo("#s2-scrim", {{opacity: 0}}, {{opacity: 1, duration: 0.3, ease: "power2.out"}}, {ts});')
    js.append(f'tl.fromTo("#s2-kick", {{opacity: 0, y: 10}}, {{opacity: 1, y: 0, duration: 0.2, ease: "power2.out"}}, {r3(ts - 0.1)});')
    if S.get("num") is not None and str(S["num"]).isdigit():
        js.append('const N = {v: 0}, num = document.getElementById("s2-num");')
        js.append(f'tl.fromTo(N, {{v: 0}}, {{v: {int(S["num"])}, duration: 0.6, ease: "power2.out", onUpdate: () => {{ num.textContent = Math.round(N.v); }}}}, {ts});')
    js.append(f'tl.fromTo("#s2-n1", {{opacity: 0, scale: 1.2, filter: "blur(10px)"}}, {{opacity: 1, scale: 1, filter: "blur(0px)", duration: 0.25, ease: "power3.out"}}, {ts});')
    js.append(f'tl.fromTo("#s2-n2", {{opacity: 0, scale: 1.2, filter: "blur(10px)"}}, {{opacity: 1, scale: 1, filter: "blur(0px)", duration: 0.25, ease: "power3.out"}}, {r3(ts + 0.26)});')
    js.append(f'tl.to(["#s2-copy", "#s2-scrim"], {{opacity: 0, filter: "blur(8px)", duration: 0.25, ease: "power2.in"}}, {r3(T_OUT - 0.2)});')
    n1 = f'<b id="s2-num">{mk(S.get("num", ""))}</b>' if S.get("num") not in (None, "") else ""
    n2 = f'<b>{mk(S.get("num2", ""))}</b>' if S.get("num2") not in (None, "") else ""
    s2 = f"""<template>
  <style>{FONTS}
    #root {{ position: absolute; inset: 0; background: {GR}; overflow: hidden; }}
    #s2-bgw {{ position: absolute; inset: 0; opacity: 0.25; }}
    #s2-bg {{ position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; object-fit: cover; }}
    .s2-c {{ position: absolute; width: {CW}px; height: {CH}px; border-radius: 10px; overflow: hidden; background: #15110d; border: 1px solid rgba(255,255,255,0.2); }}
    .s2-hero {{ z-index: 5; }}
    .s2-v {{ position: absolute; left: 0; top: 0; width: 100%; height: 100%; object-fit: cover; }}
    .s2-g {{ position: absolute; font-family: "XHei"; font-weight: 700; font-size: 28px; letter-spacing: 0.24em; color: {INK}; white-space: nowrap; }}
    .s2-g i {{ font-style: normal; font-family: "Montserrat", sans-serif; font-weight: 600; color: {A}; margin-right: 14px; letter-spacing: 0.1em; }}
    #s2-scrim {{ position: absolute; left: 0; top: 330px; width: 1920px; height: 420px; background: linear-gradient(180deg, rgba(12,10,8,0) 0%, rgba(12,10,8,0.86) 22%, rgba(12,10,8,0.86) 78%, rgba(12,10,8,0) 100%); opacity: 0; }}
    #s2-copy {{ position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; display: flex; flex-direction: column; align-items: center; justify-content: center; }}
    #s2-kick {{ font-family: "XHei"; font-weight: 700; font-size: 30px; letter-spacing: 0.4em; color: {A}; margin-bottom: 10px; opacity: 0; text-shadow: 0 4px 20px rgba(0,0,0,0.9); }}
    .s2-n {{ font-family: "XSong"; font-weight: 900; font-size: 120px; line-height: 150px; color: {INK}; white-space: nowrap; text-shadow: 0 8px 40px rgba(0,0,0,0.85); opacity: 0; }}
    .s2-n b {{ display: inline-block; min-width: 190px; text-align: right; font-family: "Montserrat", sans-serif; font-weight: 700; color: {A}; font-size: 150px; margin-right: 18px; }}
    .s2-n .hl {{ color: {A}; }}
    #s2-flash {{ position: absolute; inset: 0; background: #f6ead6; opacity: 0; }}
  </style>
  <div id="root" data-composition-id="s2" data-width="1920" data-height="1080">
    <div id="s2-bgw"><video id="s2-bg" class="clip" src="assets/v/{ctx['plates']['wall']}" data-start="0" data-duration="{S2D}" data-playback-rate="0.8" data-track-index="0" muted playsinline></video></div>
    {''.join(labs)}
    <div id="s2-wall" data-layout-allow-overflow data-layout-allow-overlap>{''.join(cards)}
    </div>
    <div id="s2-scrim"></div>
    <div id="s2-copy" data-layout-allow-overflow>
      <div id="s2-kick">{mk(S.get("kick", ""))}</div>
      <div id="s2-n1" class="s2-n">{n1}{mk(S.get("line1", ""))}</div>
      <div id="s2-n2" class="s2-n">{n2}{mk(S.get("line2", ""))}</div>
    </div>
    <div id="s2-flash"></div>
  </div>
{timeline_script("s2", js)}
</template>
"""
    s3 = hero_scene("s3", P, C.get("hero", {}), dict(clip=hero, world=H.get("world"), x=HX, w=HW if not H.get("world") else H["w"]),
                    S3D, r3(S2D * HR), HR, card_round=28)
    s4 = end_card("s4", P, r3(TOTAL - S3_END), ctx["plates"]["end"])

    fx = Sfx(ctx.get("sfx_gain", 1.0))
    fx.hit("fx-arrive", "whoosh.mp3", 0.3, 0.4)
    fx.hit("fx-fan", "sfx_002.mp3", T["open"] - 0.05, 0.4, dur=0.7, ms=0.3, fo=0.3)
    for k, (t, i) in enumerate(pops):
        fx.hit(f"fx-pop{k}", "sfx_003.mp3", t, 0.32)
    fx.hit("fx-close", "whoosh.mp3", T["close"] + 0.15, 0.45)
    fx.hit("fx-riser", "sfx_010.mp3", DROP, 0.35, dur=3.1, fo=0.06)
    fx.hit("fx-boom", "sfx_007.mp3", DROP, 0.8, dur=3.2, fo=1.0)
    for k, t in enumerate(T["land"]):
        fx.hit(f"fx-land{k}", "sfx_003.mp3", t + 0.12, 0.55)
    fx.hit("fx-swell", "whoosh-cinematic.mp3", S2_END, 0.45, dur=3.3, fo=0.6)
    hosts = [("s1", 0, DROP), ("s2", DROP, S2_END), ("s3", S2_END, S3_END), ("s4", S3_END, TOTAL)]
    return dict(comps={"s1": s1, "s2": s2, "s3": s3, "s4": s4}, hosts=hosts, sfx=fx.html(), times=T,
                hero_rate=HR, hero_span=r3(S2D + S3D))
