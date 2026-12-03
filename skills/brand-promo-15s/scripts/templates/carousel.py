"""Template "carousel" (V2 轮播环 / 螺旋): 3D carousel ring turning one card per beat (0-drop) -> drop: helix bursts from
the centre + stats -> helix blows apart, hero card flies forward to full height -> hero full frame + line -> string + logo.

layout:
  ring:  8-16 clip ids around the ring (12 is the original). Each clip's "label" shows on the card and lights up in the tag list.
  helix: 12-30 clip ids for the helix (order = group order, e.g. guitar / drums / interviews / other)
  hero:  clip id that flies out of the helix and becomes the full frame (landscape source -> opens to the full shot)
copy: intro{kick,line1,line2,body,tags?}  stats{kick,num,line1,num2,line2}  hero{line1,line2,sub}
"""
import html, math
from lib.common import FONTS, DROP, TOTAL, r3, mk, plain, rgba, Sfx, hero_scene, end_card, timeline_script

NAME = "carousel"
TITLE = "V2 轮播环 / 螺旋"


def clips_used(L):
    return list(dict.fromkeys(list(L["ring"]) + list(L["helix"]) + [L["hero"]]))


def validate(cfg):
    L = cfg["layout"]; err = []
    if not 8 <= len(L.get("ring", [])) <= 16: err.append("layout.ring 需要 8–16 张")
    if not 12 <= len(L.get("helix", [])) <= 30: err.append("layout.helix 需要 12–30 张")
    if not L.get("hero"): err.append("layout.hero 必填")
    return err


def times(G):
    T = {}
    T["steps"] = G.between(0.9, 4.2)[:8]
    T["list"] = T["steps"][1] if len(T["steps"]) > 1 else 1.4
    T["whip"] = r3(DROP - 0.6)
    T["stats"] = G.after(DROP, 2)
    T["stats2"] = G.after(DROP, 4)
    T["s2_end"] = G.snap(9.9, 9.6, 10.1)
    T["s3_end"] = max(G.between(11.0, 11.4) or [11.3])
    T["out"] = r3(T["s2_end"] - 0.93)      # helix blows apart, hero flies in
    return T


def build(ctx):
    P, G, C, L, K = ctx["P"], ctx["grid"], ctx["copy"], ctx["layout"], ctx["clips"]
    A, INK, MUTE, GR = P["accent"], P["ink"], P["mute"], P["ground"]
    T = times(G)
    S2_END, S3_END = T["s2_end"], T["s3_end"]
    S2D, S3D = r3(S2_END - DROP), r3(S3_END - S2_END)
    rate = lambda c, span, cap: r3(min(cap, (K[c]["d"] - 0.06) / span))
    hero = L["hero"]; H = ctx["hero"]
    HR = r3(min(0.45, (K[hero]["d"] - 0.06) / (S2D + S3D)))
    HX, HW = H["x"], H["w"]
    mark = html.escape(plain(P["name"])[:1])

    # ------------------------------------------------ s1 ring
    RING = L["ring"]; n = len(RING)
    RW, RH = 270, 480
    RR = r3(max(520, 640 * n / 12)); RCX, RCY = 1250, 540
    STEP = 360 / n
    tags = C["intro"].get("tags") or list(dict.fromkeys(K[c].get("label", "") for c in RING if K[c].get("label")))
    cards, js = [], []
    for i, c in enumerate(RING):
        lab = K[c].get("label", "")
        cards.append(f"""
        <div id="s1-c{i}" class="s1-c">
          <div class="s1-face s1-front">
            <video id="s1-v{i}" class="clip s1-v" src="assets/v/{c}.mp4" data-start="0" data-duration="{DROP}" data-playback-rate="{rate(c, DROP, 0.55)}" data-track-index="{2 + i % 3}" muted playsinline></video>
            <div class="s1-fshade"></div>
            {f'<div class="s1-lab" data-layout-ignore>{mk(lab)}</div>' if lab else ''}
          </div>
          <div class="s1-face s1-back"><div class="s1-backin" data-layout-ignore><span>{mark}</span></div></div>
        </div>""")
        a = math.radians(i * STEP)
        js.append(f'tl.set("#s1-c{i}", {{x: {r3(RR * math.sin(a))}, z: {r3(RR * math.cos(a))}, rotationY: {r3(i * STEP)}}}, 0);')
    js.append('tl.fromTo("#s1-tilt", {y: 140, rotationX: -24, opacity: 1}, {y: 0, rotationX: -9, opacity: 1, duration: 0.9, ease: "power4.out"}, 0);')
    js.append('tl.fromTo("#s1-ring", {rotationY: 40}, {rotationY: 0, duration: 0.9, ease: "power3.out"}, 0);')
    for k, t in enumerate(T["steps"]):
        js.append(f'tl.to("#s1-ring", {{rotationY: {r3(-(k + 1) * STEP)}, duration: 0.34, ease: "power3.out"}}, {t});')
    front = [(0, RING[0])] + [(t + 0.1, RING[(k + 1) % n]) for k, t in enumerate(T["steps"])]
    front = list({r3(max(t, T["list"])): c for t, c in front}.items())
    for t, c in front:
        lab = K[c].get("label")
        if lab in tags:
            js.append(f'tl.to(".s1-ins", {{color: "{MUTE}", duration: 0.06, ease: "none"}}, {t});')
            js.append(f'tl.to("#s1-w{tags.index(lab)}", {{color: "{A}", duration: 0.06, ease: "none"}}, {t});')
    js.append('tl.set("#s1-kick", {opacity: 1}, 0);')
    js.append('tl.fromTo("#s1-l1", {opacity: 0, filter: "blur(8px)"}, {opacity: 1, filter: "blur(0px)", duration: 0.25, ease: "power2.out"}, 0.42);')
    js.append(f'tl.fromTo("#s1-l2", {{opacity: 0, filter: "blur(8px)"}}, {{opacity: 1, filter: "blur(0px)", duration: 0.2, ease: "power2.out"}}, {T["steps"][0] if T["steps"] else 0.95});')
    js.append('tl.fromTo("#s1-body", {opacity: 0, filter: "blur(8px)"}, {opacity: 1, filter: "blur(0px)", duration: 0.2, ease: "power2.out"}, 1.1);')
    js.append(f'tl.fromTo("#s1-list", {{opacity: 0}}, {{opacity: 1, duration: 0.2, ease: "power2.out"}}, {T["list"]});')
    js.append('tl.to(["#s1-kick", "#s1-l1", "#s1-l2", "#s1-body", "#s1-list"], {opacity: 0, filter: "blur(10px)", duration: 0.2, ease: "power2.in", stagger: 0.04}, 4.3);')
    js.append(f'tl.to("#s1-ring", {{rotationY: {r3(-len(T["steps"]) * STEP - 540)}, duration: {r3(DROP - T["whip"])}, ease: "power3.in"}}, {T["whip"]});')
    js.append(f'tl.to("#s1-tilt", {{x: {960 - RCX}, z: 900, rotationX: 0, duration: {r3(DROP - 4.3)}, ease: "power3.in"}}, 4.3);')
    js.append(f'tl.fromTo("#s1-flash", {{opacity: 0}}, {{opacity: 1, duration: 0.12, ease: "power2.in"}}, {r3(DROP - 0.12)});')
    words = " · ".join(f'<span id="s1-w{j}" class="s1-ins">{mk(w)}</span>' for j, w in enumerate(tags))
    I = C["intro"]
    s1 = f"""<template>
  <style>{FONTS}
    #root {{ position: absolute; inset: 0; background: {GR}; overflow: hidden; }}
    #s1-bg {{ position: absolute; inset: 0; background: radial-gradient(ellipse at 65% 50%, {P.get("glow", "#2a1f14")} 0%, {GR} 70%); }}
    #s1-stage {{ position: absolute; inset: 0; perspective: 2000px; perspective-origin: {RCX}px {RCY - 40}px; }}
    #s1-tilt {{ position: absolute; left: {RCX - RW / 2}px; top: {RCY - RH / 2}px; width: {RW}px; height: {RH}px; transform-style: preserve-3d; }}
    #s1-ring {{ position: absolute; inset: 0; transform-style: preserve-3d; }}
    .s1-c {{ position: absolute; left: 0; top: 0; width: {RW}px; height: {RH}px; transform-style: preserve-3d; }}
    .s1-face {{ position: absolute; inset: 0; border-radius: 16px; overflow: hidden; backface-visibility: hidden; -webkit-backface-visibility: hidden; }}
    .s1-front {{ background: #15110d; border: 1px solid rgba(255,255,255,0.22); }}
    .s1-v {{ position: absolute; left: 0; top: 0; width: {RW}px; height: {RH}px; object-fit: cover; }}
    .s1-fshade {{ position: absolute; inset: 0; background: linear-gradient(180deg, rgba(0,0,0,0) 70%, rgba(0,0,0,0.6) 100%); }}
    .s1-lab {{ position: absolute; left: 22px; bottom: 20px; color: {INK}; font-family: "XHei"; font-weight: 700; font-size: 24px; letter-spacing: 0.2em; }}
    .s1-back {{ transform: rotateY(180deg); background: #17120d; border: 1px solid {rgba(A, 0.45)}; }}
    .s1-backin {{ position: absolute; inset: 14px; border-radius: 10px; border: 1px solid {rgba(A, 0.4)};
      background: repeating-linear-gradient(135deg, {rgba(A, 0.07)} 0 2px, rgba(0,0,0,0) 2px 14px); display: flex; align-items: center; justify-content: center; }}
    .s1-backin span {{ font-family: "XSong", "Montserrat", sans-serif; font-weight: 900; font-size: 110px; color: {rgba(A, 0.6)}; }}
    #s1-text {{ position: absolute; left: 150px; top: 230px; width: 720px; }}
    #s1-kick {{ font-family: "Montserrat", "XHei", sans-serif; font-weight: 600; font-size: 28px; letter-spacing: 0.42em; color: {A}; white-space: nowrap; }}
    #s1-kick b {{ font-family: "XHei"; font-weight: 700; letter-spacing: 0.3em; }}
    .s1-line {{ margin-top: 20px; font-family: "XSong"; font-weight: 900; font-size: 112px; line-height: 134px; color: {INK}; white-space: nowrap; text-shadow: 0 6px 30px rgba(0,0,0,0.7); }}
    .s1-line .hl {{ color: {A}; }}
    #s1-body {{ margin-top: 40px; font-family: "XHeiL"; font-weight: 400; font-size: 28px; line-height: 44px; letter-spacing: 0.04em; color: {INK}; white-space: nowrap; text-shadow: 0 4px 20px rgba(0,0,0,0.8); }}
    #s1-list {{ margin-top: 26px; font-family: "XHeiL"; font-weight: 400; font-size: 28px; letter-spacing: 0.06em; color: {MUTE}; white-space: nowrap; }}
    .s1-ins {{ color: {MUTE}; }}
    #s1-flash {{ position: absolute; inset: 0; background: #f6ead6; opacity: 0; }}
  </style>
  <div id="root" data-composition-id="s1" data-width="1920" data-height="1080">
    <div id="s1-bg"></div>
    <div id="s1-stage" data-layout-allow-overflow data-layout-allow-overlap>
      <div id="s1-tilt"><div id="s1-ring">{''.join(cards)}
      </div></div>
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

    # ------------------------------------------------ s2 helix
    HELIX = [c for c in L["helix"]]; m = len(HELIX)
    HCW, HCH, HRAD, HSTEP = 200, 356, 600, 30
    HDY = r3(min(38, 900 / max(1, m)))
    OUT_T = r3(T["out"] - DROP)
    cards, js = [], []
    for i, c in enumerate(HELIX):
        cards.append(f"""
        <div id="s2-c{i}" class="s2-c"><video id="s2-v{i}" class="clip s2-v" src="assets/v/{c}.mp4" data-start="0" data-duration="{S2D}" data-playback-rate="{rate(c, S2D, 0.5)}" data-track-index="{2 + i % 4}" muted playsinline></video></div>""")
        a = i * HSTEP; y = (i - (m - 1) / 2) * HDY
        x, z = HRAD * math.sin(math.radians(a)), HRAD * math.cos(math.radians(a))
        js.append(f'tl.fromTo("#s2-c{i}", {{x: 0, y: 0, z: -400, rotationY: {a}, scale: 0.2, opacity: 0}}, {{x: {r3(x)}, y: {r3(y)}, z: {r3(z)}, scale: 1, opacity: 1, duration: 0.7, ease: "expo.out"}}, {r3(0.012 * i)});')
        js.append(f'tl.to("#s2-c{i}", {{x: {r3(x * 2.6)}, z: {r3(z * 2.6)}, y: {r3(y * 1.6)}, opacity: 0, duration: 0.8, ease: "power3.in"}}, {r3(OUT_T + 0.01 * (m - i))});')
    js.append(f'tl.fromTo("#s2-helix", {{rotationY: 30, y: 120}}, {{rotationY: -230, y: -120, duration: {S2D}, ease: "power1.inOut"}}, 0);')
    for t in G.between(DROP + 0.05, S2_END - 0.3):
        js.append(f'tl.fromTo("#s2-pulse", {{scale: 1.035}}, {{scale: 1, duration: 0.3, ease: "power2.out", immediateRender: false}}, {r3(t - DROP)});')
    js.append('tl.fromTo("#s2-flash", {opacity: 1}, {opacity: 0, duration: 0.35, ease: "power2.out"}, 0);')
    S = C["stats"]; ts, ts2 = r3(T["stats"] - DROP), r3(T["stats2"] - DROP)
    js.append(f'tl.fromTo("#s2-kick", {{opacity: 0, y: 10}}, {{opacity: 1, y: 0, duration: 0.2, ease: "power2.out"}}, {r3(ts - 0.1)});')
    if S.get("num") is not None and str(S["num"]).isdigit():
        js.append('const N = {v: 0}, num = document.getElementById("s2-num");')
        js.append(f'tl.fromTo(N, {{v: 0}}, {{v: {int(S["num"])}, duration: 0.6, ease: "power2.out", onUpdate: () => {{ num.textContent = Math.round(N.v); }}}}, {ts});')
    js.append(f'tl.fromTo("#s2-n1", {{opacity: 0, scale: 1.25, filter: "blur(10px)"}}, {{opacity: 1, scale: 1, filter: "blur(0px)", duration: 0.25, ease: "power3.out"}}, {ts});')
    js.append(f'tl.fromTo("#s2-n2", {{opacity: 0, scale: 1.25, filter: "blur(10px)"}}, {{opacity: 1, scale: 1, filter: "blur(0px)", duration: 0.25, ease: "power3.out"}}, {ts2});')
    js.append(f'tl.to("#s2-copy", {{opacity: 0, scale: 0.92, filter: "blur(10px)", duration: 0.25, ease: "power2.in"}}, {r3(OUT_T - 0.2)});')
    hs = r3(OUT_T + 0.15)
    js.append(f'tl.fromTo("#s2-hero", {{z: -2600, rotationY: -160, opacity: 0, borderRadius: 24}}, {{z: 0, rotationY: 0, opacity: 1, borderRadius: 0, duration: {r3(S2D - hs - 0.05)}, ease: "power3.out"}}, {hs});')
    js.append(f'tl.fromTo("#s2-hshade", {{opacity: 0.5}}, {{opacity: 0, duration: 0.6, ease: "power2.out"}}, {r3(S2D - 0.7)});')
    n1 = f'<b id="s2-num">{mk(S.get("num", ""))}</b>' if S.get("num") not in (None, "") else ""
    n2 = f'<b>{mk(S.get("num2", ""))}</b>' if S.get("num2") not in (None, "") else ""
    s2 = f"""<template>
  <style>{FONTS}
    #root {{ position: absolute; inset: 0; background: {GR}; overflow: hidden; }}
    #s2-bgw {{ position: absolute; inset: 0; opacity: 0.22; }}
    #s2-bg {{ position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; object-fit: cover; }}
    #s2-stage {{ position: absolute; inset: 0; perspective: 1800px; perspective-origin: 960px 540px; }}
    #s2-pulse {{ position: absolute; inset: 0; transform-style: preserve-3d; }}
    #s2-helix {{ position: absolute; left: {960 - HCW / 2}px; top: {540 - HCH / 2}px; width: {HCW}px; height: {HCH}px; transform-style: preserve-3d; }}
    .s2-c {{ position: absolute; left: 0; top: 0; width: {HCW}px; height: {HCH}px; border-radius: 12px; overflow: hidden; background: #15110d; border: 1px solid rgba(255,255,255,0.22); }}
    .s2-v {{ position: absolute; left: 0; top: 0; width: {HCW}px; height: {HCH}px; object-fit: cover; }}
    #s2-hstage {{ position: absolute; inset: 0; perspective: 1800px; perspective-origin: 960px 540px; }}
    #s2-hero {{ position: absolute; left: {HX}px; top: 0; width: {HW}px; height: 1080px; overflow: hidden; background: #15110d; opacity: 0; }}
    #s2-hv {{ position: absolute; left: 0; top: 0; width: {HW}px; height: 1080px; object-fit: cover; }}
    #s2-hshade {{ position: absolute; inset: 0; background: {GR}; }}
    #s2-copy {{ position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; display: flex; flex-direction: column; align-items: center; justify-content: center; }}
    .s2-n {{ font-family: "XSong"; font-weight: 900; font-size: 120px; line-height: 150px; color: {INK}; white-space: nowrap; text-shadow: 0 8px 40px rgba(0,0,0,0.85), 0 0 4px rgba(0,0,0,0.6); }}
    .s2-n .hl {{ color: {A}; }}
    #s2-kick {{ font-family: "XHei"; font-weight: 700; font-size: 30px; letter-spacing: 0.4em; color: {A}; margin-bottom: 10px; text-shadow: 0 4px 20px rgba(0,0,0,0.9), 0 0 4px rgba(0,0,0,0.7); }}
    .s2-n b {{ display: inline-block; min-width: 190px; text-align: right; font-family: "Montserrat", sans-serif; font-weight: 700; color: {A}; font-size: 150px; margin-right: 18px; }}
    #s2-flash {{ position: absolute; inset: 0; background: #f6ead6; opacity: 0; }}
  </style>
  <div id="root" data-composition-id="s2" data-width="1920" data-height="1080">
    <div id="s2-bgw"><video id="s2-bg" class="clip" src="assets/v/{ctx['plates']['wall']}" data-start="0" data-duration="{S2D}" data-playback-rate="0.5" data-track-index="0" muted playsinline></video></div>
    <div id="s2-stage" data-layout-allow-overflow data-layout-allow-overlap>
      <div id="s2-pulse"><div id="s2-helix">{''.join(cards)}
      </div></div>
    </div>
    <div id="s2-copy" data-layout-allow-overflow>
      <div id="s2-kick">{mk(S.get("kick", ""))}</div>
      <div id="s2-n1" class="s2-n">{n1}{mk(S.get("line1", ""))}</div>
      <div id="s2-n2" class="s2-n">{n2}{mk(S.get("line2", ""))}</div>
    </div>
    <div id="s2-hstage" data-layout-allow-overflow data-layout-allow-overlap>
      <div id="s2-hero"><video id="s2-hv" class="clip" src="assets/v/{hero}.mp4" data-start="0" data-duration="{S2D}" data-playback-rate="{HR}" data-track-index="1" muted playsinline></video><div id="s2-hshade"></div></div>
    </div>
    <div id="s2-flash"></div>
  </div>
{timeline_script("s2", js)}
</template>
"""
    s3 = hero_scene("s3", P, C.get("hero", {}), dict(clip=hero, world=H.get("world"), x=HX, w=HW), S3D, r3(S2D * HR), HR)
    s4 = end_card("s4", P, r3(TOTAL - S3_END), ctx["plates"]["end"])

    fx = Sfx(ctx.get("sfx_gain", 1.0))
    fx.hit("fx-arrive", "whoosh.mp3", 0.3, 0.45)
    for k, t in enumerate(T["steps"]):
        fx.hit(f"fx-tick{k}", "sfx_003.mp3", t + 0.06, 0.4)
    fx.hit("fx-whip", "whoosh.mp3", T["whip"] + 0.1, 0.5)
    fx.hit("fx-riser", "sfx_010.mp3", DROP, 0.4, dur=3.1, fo=0.06)
    fx.hit("fx-boom", "sfx_007.mp3", DROP, 0.85, dur=3.2, fo=1.0)
    fx.hit("fx-burst", "sfx_008.mp3", DROP + 0.1, 0.6)
    fx.hit("fx-swell", "whoosh-cinematic.mp3", S2_END, 0.5, dur=3.3, fo=0.6)
    hosts = [("s1", 0, DROP), ("s2", DROP, S2_END), ("s3", S2_END, S3_END), ("s4", S3_END, TOTAL)]
    return dict(comps={"s1": s1, "s2": s2, "s3": s3, "s4": s4}, hosts=hosts, sfx=fx.html(), times=T)
