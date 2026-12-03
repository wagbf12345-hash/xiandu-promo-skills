"""Template "promo" (原宣传片): a plucked string raises the brand name -> the string's last point grows into a frosted
card; slot-machine copy rolls while the card cuts between instruments on the beat -> the camera pulls back on a paper
ground to five composition cards whose guide lines draw on half-beats -> whip into the numbers over full-frame shots
-> the string returns with the logo.  No drop: scene edges snap to beats near 3.68 / 7.37 / 11.05 / 12.43 s.

layout:
  reel:    2-6 clip ids (9:16) cut on every 2nd beat inside the card; clip "label" shows on the card
  compose: 3-5 cards [{clip, guide, title?, en?}]; guide = leading | diagonal | triangle | vertical | center.
           The middle card is the one the reel card match-cuts into.
  stats:   1-4 clip ids with "kind": "full" (16:9 full frame) flashing behind the numbers
copy: intro{hud_l, hud_r, line}  philosophy{kick, w1, slot1[], w2, slot2[], body}  compose{title, sub}
      stats{kick, num, line1, small, chips:[[num, label], ...]}
"""
import html
from lib.common import FONTS, TOTAL, r3, mk, plain, rgba, end_card, timeline_script

NAME = "promo"
TITLE = "原宣传片（琴弦 / 滚字 / 构图卡）"
DROP_ALIGN = False

GUIDES = {   # svg path in a 544x784 frame, node (cx, cy), default title / english
    "leading": ("M0,784 L300,330 L544,784", (300, 330), "引导线", "LEADING"),
    "diagonal": ("M40,744 L504,40", (272, 392), "对角线", "DIAGONAL"),
    "triangle": ("M300,170 L500,640 L110,640 Z", (300, 170), "三角", "TRIANGLE"),
    "vertical": ("M272,30 L272,754", (272, 392), "竖直", "VERTICAL"),
    "center": ("M272,282 A110,110 0 1 1 271.9,282 M272,212 L272,572 M92,392 L452,392", (272, 392), "中心点", "CENTER"),
}


def clips_used(L):
    return list(dict.fromkeys(list(L["reel"]) + [c["clip"] for c in L["compose"]] + list(L["stats"])))


def blurs(L):
    mid = L["compose"][len(L["compose"]) // 2]["clip"]
    return [(c, 18, 0.08) for c in list(L["reel"]) + [mid] + [c["clip"] for c in L["compose"]]]


def validate(cfg):
    L = cfg["layout"]; err = []
    if not 2 <= len(L.get("reel", [])) <= 6: err.append("layout.reel 需要 2–6 张")
    if not 3 <= len(L.get("compose", [])) <= 5: err.append("layout.compose 需要 3–5 张")
    for c in L.get("compose", []):
        if c.get("guide") not in GUIDES: err.append(f"compose.guide 只能是 {list(GUIDES)}，收到 {c.get('guide')!r}")
    if not 1 <= len(L.get("stats", [])) <= 4: err.append("layout.stats 需要 1–4 段")
    for s in L.get("stats", []):
        if cfg.get("clips", {}).get(s, {}).get("kind") != "full": err.append(f"stats 里的 {s} 要设 \"kind\": \"full\"")
    return err


def build(ctx):
    P, G, C, L, K = ctx["P"], ctx["grid"], ctx["copy"], ctx["layout"], ctx["clips"]
    A, INK, MUTE, GR = P["accent"], P["ink"], P["mute"], P["ground"]
    AD = P.get("accent_dark", "#a5702e")
    T1, T2 = G.snap(3.68, 3.3, 4.1), G.snap(7.37, 7.0, 7.8)
    T3, T4 = G.snap(11.05, 10.7, 11.4), G.snap(12.43, 12.1, 12.7)
    iv = [b - a for a, b in zip(G.b, G.b[1:]) if 0.25 < b - a < 1.0]
    B = r3(sorted(iv)[len(iv) // 2] if iv else 0.46)
    def beat(start, n):        # n-th beat at/after `start`, relative to start
        c = [x for x in G.b if x >= start - 0.03]
        return r3((c[n] if n < len(c) else start + n * B) - start)

    # ------------------------------------------------ s1 the string + brand name
    D1 = r3(T1)
    I = C.get("intro", {})
    name = list(plain(P["name"])); fs = int(min(300, 1500 / max(1, len(name)) - 44))
    chars = "".join(f'<span id="s1-c{i}" class="s1-ch">{html.escape(c)}</span>' for i, c in enumerate(name))
    en = "".join(f"<span>{html.escape(c)}</span>" for c in P.get("en", "") if c != " ")
    line = I.get("line", "")
    parts, buf, i = [], "", 0
    while i < len(line):
        if line[i] == "[":
            if buf: parts.append((buf, False)); buf = ""
            j = line.index("]", i); parts.append((line[i + 1:j], True)); i = j + 1; continue
        buf += line[i]; i += 1
    if buf: parts.append((buf, False))
    HLC = ' class="hl"'
    cn = "".join(f'<span{HLC if h else ""}>{html.escape(t)}</span>' for t, h in parts)
    p1, p2 = beat(0, 2), beat(0, 6)
    rise = [r3(p1 + 0.03 + 0.12 * k) for k in range(len(name))]
    js_chars = "\n".join(f'      tl.fromTo("#s1-c{k}", {{ y: 344 }}, {{ y: 0, duration: 1.0, ease: "expo.out" }}, {rise[k]});\n'
                         f'      tl.to("#s1-c{k}", {{ y: 344, duration: 0.26, ease: "power3.in" }}, {r3(D1 - 0.7 + 0.04 * k)});' for k in range(len(name)))
    s1 = f"""<template>
  <style>{FONTS}
    #root {{ position: absolute; inset: 0; background: {GR}; overflow: hidden; }}
    #s1-glow {{ position: absolute; inset: 0; background: radial-gradient(ellipse 900px 420px at 960px 560px, {rgba(A, 0.13)}, {rgba(A, 0)} 70%); }}
    #s1-svg {{ position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; }}
    #s1-strglow {{ filter: blur(7px); }}
    .s1-hud {{ position: absolute; font-family: "Montserrat", "XHeiL", sans-serif; font-weight: 600; font-size: 28px; letter-spacing: 0.32em; color: #6f665a; white-space: nowrap; }}
    #s1-hud-l {{ left: 120px; top: 84px; }}
    #s1-hud-r {{ right: 120px; top: 84px; text-align: right; }}
    #s1-hud-r b {{ font-family: "XHeiL"; font-weight: 400; letter-spacing: 0.2em; }}
    #s1-mask {{ position: absolute; left: 0; width: 1920px; top: 196px; height: 344px; overflow: hidden; text-align: center; }}
    .s1-ch {{ display: inline-block; font-family: "XSong"; font-weight: 900; font-size: {fs}px; line-height: 344px; color: {INK}; margin: 0 22px; }}
    #s1-en {{ position: absolute; left: 0; width: 1920px; top: 572px; text-align: center; font-family: "Montserrat", sans-serif; font-weight: 600; font-size: 30px; letter-spacing: 0.95em; color: #b8ab98; padding-left: 0.95em; }}
    #s1-en span {{ display: inline-block; }}
    #s1-cn {{ position: absolute; left: 0; width: 1920px; top: 650px; text-align: center; font-family: "XHeiL"; font-weight: 400; font-size: 34px; letter-spacing: 0.14em; color: #efe6d8; }}
    #s1-cn span {{ display: inline-block; }}
    #s1-cn .hl {{ color: {A}; }}
  </style>
  <div id="root" data-composition-id="s1" data-width="1920" data-height="1080">
    <div id="s1-glow"></div>
    <div id="s1-hud-l" class="s1-hud">{mk(I.get("hud_l", ""))}</div>
    <div id="s1-hud-r" class="s1-hud">{mk(I.get("hud_r", ""))}</div>
    <div id="s1-mask" data-layout-allow-overflow>{chars}</div>
    <svg id="s1-svg" viewBox="0 0 1920 1080" data-layout-ignore>
      <path id="s1-strglow" d="" fill="none" stroke="{A}" stroke-width="9" stroke-linecap="round" opacity="0.45" />
      <path id="s1-str" d="" fill="none" stroke="#f0dfc0" stroke-width="2.4" stroke-linecap="round" />
      <circle id="s1-dot" cx="960" cy="540" r="7" fill="#f0dfc0" />
    </svg>
    <div id="s1-en">{en}</div>
    <div id="s1-cn">{cn}</div>
  </div>
  <script>
    (function () {{
      const D = {D1}, X0 = 160, X1 = 1760, Y = 540;
      const plucks = [ {{ t: {p1}, a: 46 }}, {{ t: {p2}, a: 16 }} ];
      const P = {{ t: 0 }};
      const str = document.getElementById("s1-str"), glow = document.getElementById("s1-strglow"), dot = document.getElementById("s1-dot");
      const eo = (x) => (x >= 1 ? 1 : 1 - Math.pow(2, -10 * x));
      const ei = (x) => x * x * x;
      function reveal(t) {{
        const open = t <= 0 ? 0 : eo(Math.min(1, t / 0.55));
        const close = t < D - 0.48 ? 0 : ei(Math.min(1, (t - (D - 0.48)) / 0.3));
        return Math.max(0, open * (1 - close));
      }}
      function draw() {{
        const t = P.t, r = reveal(t);
        const cx = (X0 + X1) / 2, hw = ((X1 - X0) / 2) * r, a = cx - hw, b = cx + hw;
        let d = "";
        for (let i = 0; i <= 72; i++) {{
          const u = i / 72;
          let off = 0;
          for (const p of plucks) {{
            const tau = t - p.t;
            if (tau <= 0) continue;
            const env = p.a * Math.exp(-2.6 * tau) * (1 - Math.exp(-tau / 0.025));
            const w = 2 * Math.PI * 6.2 * tau;
            off += env * (Math.sin(Math.PI * u) * Math.cos(w) + 0.32 * Math.sin(2 * Math.PI * u) * Math.cos(1.73 * w + 0.6));
          }}
          d += (i ? "L" : "M") + (a + (b - a) * u).toFixed(1) + "," + (Y + off * r).toFixed(1);
        }}
        str.setAttribute("d", d); glow.setAttribute("d", d);
        let g = 0.12;
        for (const p of plucks) {{ const tau = t - p.t; if (tau > 0) g += 0.75 * (p.a / 46) * Math.exp(-2.2 * tau); }}
        glow.setAttribute("opacity", Math.min(0.9, g).toFixed(3));
        dot.setAttribute("r", (r < 0.04 ? 7 : 0).toString());
      }}
      const tl = gsap.timeline({{ paused: true }});
      tl.to(P, {{ t: D, duration: D, ease: "none", onUpdate: draw }}, 0);
{js_chars}
      tl.fromTo("#s1-en span", {{ opacity: 0.0, filter: "blur(5px)" }}, {{ opacity: 1, filter: "blur(0px)", duration: 0.2, ease: "power2.out", stagger: 0.05 }}, {beat(0, 3)});
      tl.to("#s1-en", {{ opacity: 0, filter: "blur(8px)", duration: 0.18, ease: "power2.in" }}, {r3(D1 - 0.7)});
      tl.fromTo("#s1-cn span", {{ opacity: 0, color: "#4a433b" }}, {{ opacity: 1, duration: 0.14, ease: "power1.out", stagger: 0.1 }}, {r3(beat(0, 3) + 0.22)});
      tl.to("#s1-cn span:not(.hl)", {{ color: "#efe6d8", duration: 0.4, ease: "power2.out", stagger: 0.1 }}, {r3(beat(0, 3) + 0.28)});
      tl.to("#s1-cn .hl", {{ color: "{A}", duration: 0.4, ease: "power2.out" }}, {r3(beat(0, 3) + 0.38)});
      tl.to("#s1-cn span", {{ opacity: 0, filter: "blur(8px)", duration: 0.16, ease: "power2.in", stagger: 0.04 }}, {r3(D1 - 0.68)});
      tl.to(".s1-hud", {{ opacity: 0, duration: 0.2, ease: "power2.in" }}, {r3(D1 - 0.58)});
      tl.to("#s1-glow", {{ opacity: 0, duration: 0.3, ease: "power2.in" }}, {r3(D1 - 0.48)});
      draw();
      window.__timelines["s1"] = tl;
    }})();
  </script>
</template>
"""

    # ------------------------------------------------ s2 frosted card + slot-machine copy
    D2 = r3(T2 - T1)
    R = L["reel"]; nr = len(R)
    cuts = [0] + [beat(T1, 2 * k) for k in range(1, nr)]
    spans = [(cuts[k], (cuts[k + 1] if k + 1 < nr else D2)) for k in range(nr)]
    bgv, fgv, labs = [], [], []
    for k, (c, (a, b)) in enumerate(zip(R, spans)):
        d = r3(b - a); rt = r3(min(1.0, (K[c]["d"] - 0.06) / d))
        bgv.append(f'<video id="s2-b{k}" class="clip s2-bg" src="assets/v/{c}_B.mp4" data-start="{a}" data-duration="{d}" data-playback-rate="{rt}" data-track-index="0" muted playsinline></video>')
        fgv.append(f'<video id="s2-v{k}" class="clip s2-v" src="assets/v/{c}.mp4" data-start="{a}" data-duration="{d}" data-playback-rate="{rt}" data-track-index="1" muted playsinline></video>')
        if K[c].get("label"):
            labs.append(f'<div id="s2-lab{k}" class="clip s2-lab" data-start="{a}" data-duration="{d}" data-track-index="2"><i>{k + 1:02d}</i>{mk(K[c]["label"])}</div>')
    Ph = C.get("philosophy", {})
    sl1, sl2 = Ph.get("slot1") or [""], Ph.get("slot2") or [""]
    col = lambda ws: "".join(f"<span data-layout-allow-occlusion>{mk(w)}</span>" for w in ws)
    js = []
    js.append('tl.fromTo("#s2-plate", {scale: 0.012, borderRadius: 300}, {scale: 1, borderRadius: 34, duration: 0.6, ease: "expo.out"}, 0);')
    js.append('tl.fromTo("#s2-plate", {x: -350}, {x: 0, duration: 0.62, ease: "power3.inOut", immediateRender: true}, 0.38);')
    js.append('tl.fromTo("#s2-bgw", {opacity: 0}, {opacity: 0.6, duration: 0.5, ease: "power2.out"}, 0.2);')
    for t in cuts[1:]:
        js.append(f'tl.fromTo("#s2-fz", {{scale: 1.14}}, {{scale: 1, duration: 0.5, ease: "expo.out"}}, {t});')
    js.append('tl.fromTo("#s2-kick", {opacity: 0, filter: "blur(8px)"}, {opacity: 1, filter: "blur(0px)", duration: 0.18, ease: "power2.out"}, 0.3);')
    js.append('tl.fromTo("#s2-w1", {opacity: 0, filter: "blur(8px)"}, {opacity: 1, filter: "blur(0px)", duration: 0.16, ease: "power2.out"}, 0.36);')
    js.append('tl.fromTo("#s2-w2", {opacity: 0, filter: "blur(8px)"}, {opacity: 1, filter: "blur(0px)", duration: 0.16, ease: "power2.out"}, 0.74);')
    js.append(f'tl.fromTo("#s2-col1", {{y: 150, filter: "blur(6px)"}}, {{y: 0, filter: "blur(0px)", duration: 0.5, ease: "expo.out"}}, {beat(T1, 1)});')
    js.append(f'tl.fromTo("#s2-col2", {{y: 150, filter: "blur(6px)"}}, {{y: 0, filter: "blur(0px)", duration: 0.5, ease: "expo.out"}}, {beat(T1, 2)});')
    for cid, ws, b in (("#s2-col1", sl1, 4), ("#s2-col2", sl2, 5)):
        n = len(ws); t = beat(T1, b)
        if n >= 3:
            js.append(f'tl.to("{cid}", {{y: {-(n - 2) * 150}, duration: 0.09, ease: "none"}}, {t});')
            js.append(f'tl.to("{cid}", {{y: {-(n - 1) * 150}, duration: 0.36, ease: "expo.out"}}, {r3(t + 0.09)});')
        elif n == 2:
            js.append(f'tl.to("{cid}", {{y: -150, duration: 0.4, ease: "expo.out"}}, {t});')
    js.append('tl.fromTo("#s2-body", {opacity: 0, filter: "blur(8px)"}, {opacity: 1, filter: "blur(0px)", duration: 0.2, ease: "power2.out"}, 1.15);')
    js.append(f'tl.to(["#s2-kick", "#s2-l1", "#s2-l2", "#s2-body"], {{opacity: 0, filter: "blur(10px)", duration: 0.18, ease: "power2.in", stagger: 0.05}}, {r3(D2 - 0.57)});')
    js.append(f'tl.to("#s2-plate", {{x: -350, duration: 0.42, ease: "power3.inOut"}}, {r3(D2 - 0.49)});')
    js.append(f'tl.to("#s2-bgw", {{opacity: 0.45, duration: 0.3, ease: "power2.inOut"}}, {r3(D2 - 0.39)});')
    s2 = f"""<template>
  <style>{FONTS}
    #root {{ position: absolute; inset: 0; background: {GR}; overflow: hidden; }}
    #s2-bgw {{ position: absolute; inset: 0; opacity: 0; }}
    .s2-bg {{ position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; object-fit: cover; }}
    #s2-shade {{ position: absolute; inset: 0; background: linear-gradient(90deg, rgba(12,10,8,0.94) 0%, rgba(12,10,8,0.72) 48%, rgba(12,10,8,0.45) 100%); }}
    #s2-plate {{ position: absolute; left: 1010px; top: 120px; width: 600px; height: 840px; border-radius: 34px; background: rgba(255,255,255,0.08); border: 1px solid rgba(255,255,255,0.2);
      box-shadow: 0 40px 90px rgba(0,0,0,0.55), inset 0 1px 0 rgba(255,255,255,0.18); }}
    #s2-fw {{ position: absolute; left: 28px; top: 28px; width: 544px; height: 784px; border-radius: 22px; overflow: hidden; background: #000; }}
    #s2-fz {{ position: absolute; inset: 0; }}
    .s2-v {{ position: absolute; left: 0; top: 0; width: 544px; height: 784px; object-fit: cover; }}
    #s2-fshade {{ position: absolute; inset: 0; background: linear-gradient(180deg, rgba(0,0,0,0) 62%, rgba(0,0,0,0.6) 100%); }}
    .s2-lab {{ position: absolute; left: 34px; bottom: 30px; color: {INK}; font-family: "XHei"; font-weight: 700; font-size: 32px; letter-spacing: 0.2em; }}
    .s2-lab i {{ font-style: normal; font-family: "Montserrat", sans-serif; font-weight: 600; font-size: 28px; color: {A}; letter-spacing: 0.1em; margin-right: 18px; }}
    #s2-count {{ position: absolute; right: 34px; bottom: 32px; font-family: "Montserrat", sans-serif; font-weight: 600; font-size: 28px; color: rgba(242,235,224,0.7); letter-spacing: 0.12em; }}
    #s2-text {{ position: absolute; left: 190px; top: 250px; width: 760px; }}
    #s2-kick {{ font-family: "Montserrat", "XHei", sans-serif; font-weight: 600; font-size: 28px; letter-spacing: 0.42em; color: {A}; white-space: nowrap; }}
    #s2-kick b {{ font-family: "XHei"; font-weight: 700; letter-spacing: 0.3em; }}
    .s2-line {{ position: relative; height: 150px; margin-top: 22px; font-family: "XSong"; font-weight: 900; font-size: 128px; line-height: 150px; color: {INK}; white-space: nowrap; }}
    .s2-fixed {{ display: inline-block; vertical-align: top; }}
    .s2-slot {{ display: inline-block; vertical-align: top; height: 150px; overflow: hidden; margin-left: 18px; }}
    .s2-col {{ display: block; }}
    .s2-col span {{ display: block; height: 150px; }}
    #s2-slot2 .s2-col span {{ color: {A}; }}
    #s2-body {{ margin-top: 48px; font-family: "XHeiL"; font-weight: 400; font-size: 34px; line-height: 1.6; color: {MUTE}; letter-spacing: 0.06em; }}
  </style>
  <div id="root" data-composition-id="s2" data-width="1920" data-height="1080">
    <div id="s2-bgw">
      {chr(10).join('      ' + v for v in bgv).strip()}
    </div>
    <div id="s2-shade"></div>
    <div id="s2-text" data-layout-allow-overflow>
      <div id="s2-kick">{mk(Ph.get("kick", ""))}</div>
      <div class="s2-line" id="s2-l1"><span class="s2-fixed" id="s2-w1">{mk(Ph.get("w1", ""))}</span><span class="s2-slot" id="s2-slot1" data-layout-allow-occlusion><span class="s2-col" id="s2-col1">{col(sl1)}</span></span></div>
      <div class="s2-line" id="s2-l2"><span class="s2-fixed" id="s2-w2">{mk(Ph.get("w2", ""))}</span><span class="s2-slot" id="s2-slot2" data-layout-allow-occlusion><span class="s2-col" id="s2-col2">{col(sl2)}</span></span></div>
      <div id="s2-body">{mk(Ph.get("body", ""))}</div>
    </div>
    <div id="s2-plate">
      <div id="s2-fw">
        <div id="s2-fz" data-layout-allow-overflow>
          {chr(10).join('          ' + v for v in fgv).strip()}
        </div>
        <div id="s2-fshade"></div>
        {chr(10).join('        ' + v for v in labs).strip()}
        <div id="s2-count">{html.escape(P.get("en", ""))}</div>
      </div>
    </div>
  </div>
{timeline_script("s2", js)}
</template>
"""

    # ------------------------------------------------ s3 composition cards on paper
    D3 = r3(T3 - T2)
    CP = L["compose"]; nc = len(CP); mid = nc // 2
    cards, js = [], []
    for k, c in enumerate(CP):
        path, (nx, ny), ttl, en_ = GUIDES[c["guide"]]
        left = 660 + (k - mid) * 670
        rt = r3(min(1.0, (K[c["clip"]]["d"] - 0.06) / D3))
        cards.append(f"""
      <div class="s3-card" id="s3-c{k}" style="left:{left}px">
        <div class="s3-fw"><video id="s3-v{k}" class="clip s3-v" src="assets/v/{c['clip']}.mp4" data-start="0" data-duration="{D3}" data-playback-rate="{rt}" data-track-index="1" muted playsinline></video>
          <div class="s3-veil"></div>
          <svg class="s3-svg" viewBox="0 0 544 784"><path class="ln" id="s3-p{k}" d="{path}" /><circle class="nd" id="s3-n{k}" cx="{nx}" cy="{ny}" r="10" /></svg>
          <div class="s3-ttl">{mk(c.get("title", ttl))}</div><div class="s3-en" data-layout-ignore>{html.escape(c.get("en", en_))}</div></div>
      </div>""")
    Cm = C.get("compose", {})
    tw = Cm.get("title", "")
    tparts, buf, i = [], "", 0
    while i < len(tw):
        if tw[i] == "[":
            if buf: tparts.append((buf, False)); buf = ""
            j = tw.index("]", i); tparts.append((tw[i + 1:j], True)); i = j + 1; continue
        if tw[i] == " ":
            if buf: tparts.append((buf, False)); buf = ""
            i += 1; continue
        buf += tw[i]; i += 1
    if buf: tparts.append((buf, False))
    title = "".join(f'<span{HLC if h else ""}>{html.escape(t)}</span>' for t, h in tparts)
    b2 = beat(T2, 2)
    s3 = f"""<template>
  <style>{FONTS}
    #root {{ position: absolute; inset: 0; overflow: hidden; }}
    #s3-ground {{ position: absolute; inset: 0; background: {GR}; }}
    #s3-bg {{ position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; object-fit: cover; opacity: 0.45; }}
    #s3-shade {{ position: absolute; inset: 0; background: rgba(12,10,8,0.55); }}
    #s3-stage {{ position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; transform-origin: 960px 540px; }}
    .s3-card {{ position: absolute; top: 120px; width: 600px; height: 840px; border-radius: 34px; background: rgba(255,255,255,0.1); border: 1px solid rgba(255,255,255,0.28);
      box-shadow: 0 30px 70px rgba(0,0,0,0.35); -webkit-box-reflect: below 18px linear-gradient(transparent 64%, rgba(255,255,255,0.3)); }}
    .s3-fw {{ position: absolute; left: 28px; top: 28px; width: 544px; height: 784px; border-radius: 22px; overflow: hidden; background: #000; }}
    .s3-v {{ position: absolute; left: 0; top: 0; width: 544px; height: 784px; object-fit: cover; }}
    .s3-veil {{ position: absolute; inset: 0; background: linear-gradient(90deg, rgba(0,0,0,0.42) 0%, rgba(0,0,0,0) 46%); }}
    .s3-svg {{ position: absolute; left: 0; top: 0; width: 544px; height: 784px; }}
    .s3-svg .ln {{ fill: none; stroke: #ffffff; stroke-width: 4; stroke-linecap: round; opacity: 0.92; }}
    .s3-svg .nd {{ fill: {A}; }}
    .s3-ttl {{ position: absolute; left: 46px; top: 58px; writing-mode: vertical-rl; font-family: "XHei"; font-weight: 700; font-size: 70px; letter-spacing: 0.28em; color: #ffffff; text-shadow: 0 4px 18px rgba(0,0,0,0.45); }}
    .s3-en {{ position: absolute; left: 132px; top: 66px; writing-mode: vertical-rl; font-family: "Montserrat", sans-serif; font-weight: 600; font-size: 22px; letter-spacing: 0.6em; color: #ffffff; text-shadow: 0 2px 10px rgba(0,0,0,0.7); }}
    #s3-title {{ position: absolute; left: 0; width: 1920px; top: 104px; text-align: center; font-family: "XSong"; font-weight: 900; font-size: 72px; letter-spacing: 0.08em; color: #1b1713; white-space: nowrap; }}
    #s3-title span {{ display: inline-block; opacity: 0; }}
    #s3-title .hl {{ color: {AD}; }}
    #s3-sub {{ position: absolute; left: 0; width: 1920px; top: 206px; text-align: center; font-family: "XHei"; font-weight: 700; font-size: 30px; letter-spacing: 0.5em; color: #6e655a; padding-left: 0.5em; opacity: 0; white-space: nowrap; }}
  </style>
  <div id="root" data-composition-id="s3" data-width="1920" data-height="1080">
    <div id="s3-ground"></div>
    <video id="s3-bg" class="clip" src="assets/v/{CP[mid]['clip']}_B.mp4" data-start="0" data-duration="{D3}" data-track-index="0" muted playsinline></video>
    <div id="s3-shade"></div>
    <div id="s3-stage" data-layout-allow-overflow data-layout-allow-overlap>{''.join(cards)}
    </div>
    <div id="s3-title">{title}</div>
    <div id="s3-sub">{mk(Cm.get("sub", ""))}</div>
  </div>
  <script>
    (function () {{
      const tl = gsap.timeline({{ paused: true }});
      const B = {B};
      tl.to("#s3-ground", {{ backgroundColor: "#e9e6e0", duration: 0.5, ease: "power2.inOut" }}, 0.22);
      tl.to(["#s3-bg", "#s3-shade"], {{ opacity: 0, duration: 0.45, ease: "power2.inOut" }}, 0.22);
      tl.fromTo("#s3-stage", {{ scale: 1, y: 0 }}, {{ scale: 0.5, y: 52, duration: 0.95, ease: "power3.inOut" }}, 0.08);
      for (let i = 0; i < {nc}; i++) {{
        const p = document.getElementById("s3-p" + i);
        const L = Math.ceil(p.getTotalLength()) + 2;
        const t = {b2} + i * (B / 2);
        tl.fromTo(p, {{ strokeDasharray: L, strokeDashoffset: L }}, {{ strokeDashoffset: 0, duration: 0.55, ease: "power2.out" }}, t);
        tl.fromTo("#s3-n" + i, {{ scale: 0, transformOrigin: "50% 50%" }}, {{ scale: 1, duration: 0.35, ease: "back.out(1.6)" }}, t + 0.3);
      }}
      tl.to("#s3-title span", {{ opacity: 1, duration: 0.12, ease: "power1.out", stagger: 0.09 }}, 1.05);
      tl.fromTo("#s3-title span:not(.hl)", {{ color: "#b9b2a7" }}, {{ color: "#1b1713", duration: 0.4, ease: "power2.out", stagger: 0.09 }}, 1.05);
      tl.fromTo("#s3-title .hl", {{ color: "#d8c3a2" }}, {{ color: "{AD}", duration: 0.4, ease: "power2.out" }}, 1.32);
      tl.fromTo("#s3-sub", {{ opacity: 0, filter: "blur(8px)" }}, {{ opacity: 1, filter: "blur(0px)", duration: 0.2, ease: "power2.out" }}, 1.5);
      tl.to("#s3-stage", {{ x: -2300, duration: 0.32, ease: "power3.in" }}, {r3(D3 - 0.34)});
      tl.to(["#s3-title", "#s3-sub"], {{ opacity: 0, filter: "blur(10px)", duration: 0.16, ease: "power2.in" }}, {r3(D3 - 0.38)});
      tl.to("#s3-ground", {{ backgroundColor: "{GR}", duration: 0.26, ease: "power2.inOut" }}, {r3(D3 - 0.26)});
      window.__timelines["s3"] = tl;
    }})();
  </script>
</template>
"""

    # ------------------------------------------------ s4 numbers over full-frame shots
    D4 = r3(T4 - T3)
    ST = L["stats"]; ns = len(ST); seg = r3(D4 / ns)
    vids = "\n      ".join(f'<video id="s4-v{k}" class="clip s4-v" src="assets/v/{c}.mp4" data-start="{r3(k * seg)}" data-duration="{r3(D4 - k * seg) if k == ns - 1 else seg}" data-track-index="0" muted playsinline></video>'
                           for k, c in enumerate(ST))
    S = C.get("stats", {})
    chips = "".join(f'<span class="s4-chip"><b>{html.escape(str(n))}</b>{mk(t)}</span>' for n, t in S.get("chips", []))
    num = S.get("num", "")
    count = str(num).isdigit()
    s4 = f"""<template>
  <style>{FONTS}
    #root {{ position: absolute; inset: 0; background: {GR}; overflow: hidden; }}
    #s4-vw {{ position: absolute; inset: 0; }}
    .s4-v {{ position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; object-fit: cover; }}
    #s4-shade {{ position: absolute; inset: 0; background: radial-gradient(ellipse 1100px 600px at 960px 540px, rgba(12,10,8,0.62), rgba(12,10,8,0.86)); }}
    #s4-all {{ position: absolute; inset: 0; transform-origin: 960px 520px; }}
    #s4-kick {{ position: absolute; left: 0; width: 1920px; top: 246px; text-align: center; font-family: "XHei"; font-weight: 700; font-size: 34px; letter-spacing: 0.42em; padding-left: 0.42em; color: {A}; }}
    #s4-row {{ position: absolute; left: 0; width: 1920px; top: 300px; height: 300px; text-align: center; white-space: nowrap; }}
    #s4-num {{ display: inline-block; vertical-align: bottom; min-width: 340px; text-align: right; font-family: "Montserrat", sans-serif; font-weight: 800; font-size: 280px; line-height: 300px; color: {INK}; font-variant-numeric: tabular-nums; letter-spacing: -0.02em; }}
    #s4-unit {{ display: inline-block; vertical-align: bottom; margin-left: 48px; margin-bottom: 52px; text-align: left; font-family: "XHei"; font-weight: 700; font-size: 64px; line-height: 1.15; color: {INK}; }}
    #s4-unit small {{ display: block; font-family: "XHeiL"; font-weight: 400; font-size: 32px; color: {MUTE}; letter-spacing: 0.12em; }}
    #s4-chips {{ position: absolute; left: 0; width: 1920px; top: 676px; text-align: center; white-space: nowrap; }}
    .s4-chip {{ display: inline-block; margin: 0 12px; padding: 16px 34px; border-radius: 999px; border: 1px solid rgba(255,255,255,0.3); background: rgba(255,255,255,0.07); font-family: "XHei"; font-weight: 700; font-size: 34px; color: {INK}; letter-spacing: 0.08em; }}
    .s4-chip b {{ font-family: "Montserrat", sans-serif; font-weight: 700; color: {A}; margin-right: 12px; }}
  </style>
  <div id="root" data-composition-id="s4" data-width="1920" data-height="1080">
    <div id="s4-vw">
      {vids}
    </div>
    <div id="s4-shade"></div>
    <div id="s4-all">
      <div id="s4-kick">{mk(S.get("kick", ""))}</div>
      <div id="s4-row"><span id="s4-num">{'0' if count else mk(num)}</span><span id="s4-unit">{mk(S.get("line1", ""))}<small>{mk(S.get("small", ""))}</small></span></div>
      <div id="s4-chips">{chips}</div>
    </div>
  </div>
  <script>
    (function () {{
      const tl = gsap.timeline({{ paused: true }});
      const num = document.getElementById("s4-num");
      const C = {{ v: 0 }};
      tl.fromTo("#s4-vw", {{ x: 520 }}, {{ x: 0, duration: 0.34, ease: "expo.out" }}, 0);
      tl.fromTo("#s4-all", {{ x: 260, opacity: 0 }}, {{ x: 0, opacity: 1, duration: 0.34, ease: "expo.out" }}, 0.02);
      tl.fromTo("#s4-kick", {{ filter: "blur(8px)" }}, {{ filter: "blur(0px)", duration: 0.18, ease: "power2.out" }}, 0.05);
      {f'tl.fromTo(C, {{ v: 0 }}, {{ v: {int(num)}, duration: 0.55, ease: "expo.out", onUpdate: () => {{ num.textContent = String(Math.round(C.v)); }} }}, 0.06);' if count else ''}
      tl.fromTo("#s4-unit", {{ opacity: 0, filter: "blur(8px)" }}, {{ opacity: 1, filter: "blur(0px)", duration: 0.16, ease: "power2.out" }}, 0.3);
      tl.fromTo(".s4-chip", {{ opacity: 0, scale: 0.86, filter: "blur(6px)" }}, {{ opacity: 1, scale: 1, filter: "blur(0px)", duration: 0.22, ease: "power3.out", stagger: 0.07 }}, 0.42);
      tl.to("#s4-all", {{ scale: 1.5, opacity: 0, filter: "blur(10px)", duration: 0.22, ease: "power3.in" }}, {r3(D4 - 0.22)});
      tl.to(["#s4-vw", "#s4-shade"], {{ opacity: 0, duration: 0.2, ease: "power2.in" }}, {r3(D4 - 0.2)});
      window.__timelines["s4"] = tl;
    }})();
  </script>
</template>
"""
    endp = ctx["plates"].get("end") or (CP[min(nc - 1, mid + 1)]["clip"] + "_B.mp4")
    s5 = end_card("s5", P, r3(TOTAL - T4), endp)
    hosts = [("s1", 0, T1), ("s2", T1, T2), ("s3", T2, T3), ("s4", T3, T4), ("s5", T4, TOTAL)]
    return dict(comps={"s1": s1, "s2": s2, "s3": s3, "s4": s4, "s5": s5}, hosts=hosts, sfx="",
                times=dict(T1=T1, T2=T2, T3=T3, T4=T4, beat=B, reel_cuts=[r3(T1 + c) for c in cuts]))
