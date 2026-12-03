"""Shared pieces for every template: brand palette, fonts, copy markup, beat snapping, SFX lanes, the hero
'full frame' scene, the string + logo end card, index.html, project scaffold."""
import html, json, os, shutil

SKILL = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FPS = 30
F1 = 1 / FPS
TOTAL = 15.0
DROP = 5.0
r3 = lambda x: round(x, 3)

FONTS = """
    @font-face { font-family: "XSong"; src: local("STSongti-SC-Black"), local("Songti SC Black"), local("STSongti-SC-Bold"), local("Songti SC Bold"); font-weight: 900; }
    @font-face { font-family: "XHei"; src: local("HiraginoSansGB-W6"), local("Hiragino Sans GB W6"), local("STHeiti Medium"); font-weight: 700; }
    @font-face { font-family: "XHeiL"; src: local("HiraginoSansGB-W3"), local("Hiragino Sans GB W3"), local("STHeiti Light"); font-weight: 400; }"""

DEFAULT_BRAND = dict(name="弦度", en="XIANDU", tagline="让专业被看见，让成果[会说话]。",
                     foot="教育机构品牌影像 · 内容策划 · 专业拍摄 · 后期剪辑 · 影像调色",
                     accent="#d9a55b", ink="#f2ebe0", mute="#b2a694", ground="#0c0a08")


def palette(brand):
    b = dict(DEFAULT_BRAND); b.update({k: v for k, v in (brand or {}).items() if v is not None})
    return b


def mk(s, hl="hl"):
    """Copy markup: [word] -> highlighted span, \\n -> <br/>, **x** -> <b>x</b>. Everything else is escaped."""
    s = html.escape(str(s))
    out, i = [], 0
    while i < len(s):
        if s[i] == "[" and "]" in s[i:]:
            j = s.index("]", i); out.append(f'<span class="{hl}">{s[i + 1:j]}</span>'); i = j + 1
        elif s.startswith("**", i) and "**" in s[i + 2:]:
            j = s.index("**", i + 2); out.append(f"<b>{s[i + 2:j]}</b>"); i = j + 2
        else:
            out.append(s[i]); i += 1
    return "".join(out).replace("\n", "<br />")


def plain(s):
    return str(s).replace("[", "").replace("]", "").replace("**", "")


class Grid:
    """Beat grid of the 15 s window. snap(t) = nearest beat, after(t, k) = k-th beat after t, between(a, b)."""
    def __init__(self, beats):
        self.b = sorted(beats)

    def snap(self, t, lo=0, hi=TOTAL):
        c = [x for x in self.b if lo <= x <= hi]
        return min(c, key=lambda x: abs(x - t)) if c else t

    def after(self, t, k=1):
        c = [x for x in self.b if x > t + 0.05]
        return c[k - 1] if len(c) >= k else t + 0.5 * k

    def before(self, t, k=1):
        c = [x for x in self.b if x < t - 0.05]
        return c[-k] if len(c) >= k else t - 0.5 * k

    def between(self, a, b):
        return [x for x in self.b if a <= x <= b]


def timeline_script(cid, js):
    return f"""  <script>
    (function () {{
      const tl = gsap.timeline({{ paused: true }});
      {chr(10).join('      ' + l for l in js).strip()}
      window.__timelines["{cid}"] = tl;
    }})();
  </script>"""


# ---------------------------------------------------------------- sound
SFXLEN = {"whoosh.mp3": 0.58, "sfx_001.mp3": 0.76, "sfx_004.mp3": 0.57, "sfx_010.mp3": 10.05, "sfx_007.mp3": 4.84,
          "sfx_008.mp3": 0.34, "sfx_002.mp3": 4.26, "sfx_003.mp3": 0.24, "whoosh-cinematic.mp3": 5.56, "sfx_006.mp3": 2.08,
          "sfx_005.mp3": 4.78, "sfx_009.mp3": 0.2, "sfx_011.mp3": 2.76, "sfx_012.mp3": 2.3, "impact-bass-1.mp3": 2.12}
# measured transient peaks (s into the file)
PEAK = {"whoosh.mp3": 0.16, "sfx_001.mp3": 0.15, "sfx_004.mp3": 0.19, "sfx_008.mp3": 0.05, "sfx_003.mp3": 0.17,
        "sfx_007.mp3": 0.07, "sfx_010.mp3": 3.04, "whoosh-cinematic.mp3": 2.55, "sfx_002.mp3": 0.0}


class Sfx:
    def __init__(self, gain=1.0):
        self.out, self.lanes, self.gain = [], [], gain

    def hit(self, i, f, t, vol, dur=None, ms=None, fo=None):
        """Place file f so its transient peak lands on film time t."""
        t = r3(max(0, t - PEAK.get(f, 0) + F1)); dur = r3(min(dur or 99, SFXLEN[f] - (ms or 0), TOTAL - t))
        if dur <= 0.02: return
        lane = next((k for k, end in enumerate(self.lanes) if end <= t), None)
        if lane is None: self.lanes.append(0); lane = len(self.lanes) - 1
        self.lanes[lane] = t + dur
        a = f'<audio id="{i}" class="clip" src="assets/sfx/{f}" data-start="{t}" data-duration="{dur}"'
        if ms: a += f' data-media-start="{ms}"'
        if fo: a += f' data-fade-out="{fo}"'
        self.out.append(a + f' data-track-index="{20 + lane}" data-volume="{r3(vol * self.gain)}"></audio>')

    def html(self):
        return "\n      ".join(self.out)


# ---------------------------------------------------------------- hero full frame (scene before the end card)
def hero_scene(cid, P, copy, hero, S3D, m0, rate, card_round=0):
    """hero = dict(clip, world=dict(x, w) or None, plate) ; copy = dict(line1, line2, sub).
    world: the hero card's rect opens to the landscape shot it was cropped from.
    otherwise: the card stays full height, slides right, its own blurred shot fills the frame.
    card_round > 0: rounded corners + drop shadow on the card (the no-world branch only)."""
    A, INK, MUTE, G = P["accent"], P["ink"], P["mute"], P["ground"]
    hw = hero["w"]; hx = hero["x"]
    if card_round:
        card_radius = f"border-radius: {card_round}px;"
        card_shadow = "0 30px 90px rgba(0,0,0,0.75), 0 0 0 1px rgba(246,234,214,0.08)"
    else:
        card_radius, card_shadow = "", "0 0 80px rgba(0,0,0,0.6)"
    texts = f"""
    <div id="{cid}-text" data-layout-allow-overflow>
      <div id="{cid}-line"><div id="{cid}-a">{mk(copy.get('line1', ''))}</div><div id="{cid}-b">{mk(copy.get('line2', ''))}</div></div>
      <div id="{cid}-sub">{mk(copy.get('sub', ''))}</div>
    </div>"""
    css_text = f"""
    #{cid}-text {{ position: absolute; left: 170px; top: 470px; }}
    #{cid}-sub {{ margin-top: 30px; font-family: "XHeiL"; font-weight: 400; font-size: 32px; letter-spacing: 0.3em; color: {INK}; white-space: nowrap; text-shadow: 0 4px 20px rgba(0,0,0,0.8); }}
    #{cid}-line {{ font-family: "XSong"; font-weight: 900; font-size: 112px; line-height: 136px; color: {INK}; white-space: nowrap; text-shadow: 0 6px 30px rgba(0,0,0,0.6); }}
    #{cid}-line .hl {{ color: {A}; }}
    #{cid}-flood {{ position: absolute; inset: 0; background: {G}; opacity: 0; }}"""
    js = []
    if hero.get("world") and card_round:
        # rounded card that stays on the right (no expansion): dimmed copy of the shot behind, card clipped with rounded
        # corners, drop shadow on a wrapper so it follows the clip
        R = r3(1920 - hx - hw)
        body = f"""
    <video id="{cid}-bg" class="clip" src="assets/v/{hero['clip']}_W.mp4" data-start="0" data-duration="{S3D}" data-media-start="{m0}" data-playback-rate="{rate}" data-track-index="0" muted playsinline></video>
    <div id="{cid}-shade"></div>
    <div id="{cid}-wrap"><div id="{cid}-w"><video id="{cid}-v" class="clip" src="assets/v/{hero['clip']}_W.mp4" data-start="0" data-duration="{S3D}" data-media-start="{m0}" data-playback-rate="{rate}" data-track-index="1" muted playsinline></video></div></div>"""
        css = f"""
    #{cid}-bg {{ position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; object-fit: cover; opacity: 0; filter: brightness(1.35); }}
    #{cid}-shade {{ position: absolute; inset: 0; background: linear-gradient(90deg, rgba(12,10,8,0.6) 0%, rgba(12,10,8,0.25) 45%, rgba(12,10,8,0) 72%); opacity: 0; }}
    #{cid}-wrap {{ position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; filter: drop-shadow(0 30px 40px rgba(0,0,0,0.7)); }}
    #{cid}-w {{ position: absolute; inset: 0; clip-path: inset(0px {R}px 0px {hx}px round {card_round}px); }}
    #{cid}-v {{ position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; object-fit: cover; filter: brightness(1.4) contrast(1.04); }}"""
        js.append(f'tl.to("#{cid}-bg", {{opacity: 0.7, duration: 0.4, ease: "power2.out"}}, 0);')
        js.append(f'tl.to("#{cid}-shade", {{opacity: 1, duration: 0.45, ease: "power2.out"}}, 0.08);')
        js.append(f'tl.to("#{cid}-wrap", {{x: {r3(1150 - hx)}, duration: 0.5, ease: "expo.out"}}, 0.02);')
    elif hero.get("world"):
        body = f"""
    <div id="{cid}-w"><video id="{cid}-v" class="clip" src="assets/v/{hero['clip']}_W.mp4" data-start="0" data-duration="{S3D}" data-media-start="{m0}" data-playback-rate="{rate}" data-track-index="0" muted playsinline></video></div>
    <div id="{cid}-shade"></div>"""
        css = f"""
    #{cid}-w {{ position: absolute; inset: 0; }}
    #{cid}-v {{ position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; object-fit: cover; }}
    #{cid}-shade {{ position: absolute; inset: 0; background: linear-gradient(90deg, rgba(12,10,8,0.85) 0%, rgba(12,10,8,0.4) 45%, rgba(12,10,8,0) 72%); opacity: 0; }}"""
        js.append(f'tl.fromTo("#{cid}-w", {{clipPath: "inset(0px {r3(1920 - hx - hw)}px 0px {hx}px)"}}, {{clipPath: "inset(0px 0px 0px 0px)", duration: 0.5, ease: "expo.out"}}, 0);')
        js.append(f'tl.to("#{cid}-shade", {{opacity: 1, duration: 0.45, ease: "power2.out"}}, 0.08);')
    else:
        body = f"""
    <video id="{cid}-bg" class="clip" src="assets/v/{hero['clip']}_P.mp4" data-start="0" data-duration="{S3D}" data-media-start="{m0}" data-playback-rate="{rate}" data-track-index="0" muted playsinline></video>
    <div id="{cid}-shade"></div>
    <div id="{cid}-hero"><video id="{cid}-hv" class="clip" src="assets/v/{hero['clip']}.mp4" data-start="0" data-duration="{S3D}" data-media-start="{m0}" data-playback-rate="{rate}" data-track-index="1" muted playsinline></video></div>"""
        css = f"""
    #{cid}-bg {{ position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; object-fit: cover; opacity: 0; }}
    #{cid}-shade {{ position: absolute; inset: 0; background: linear-gradient(90deg, rgba(12,10,8,0.88) 0%, rgba(12,10,8,0.5) 50%, rgba(12,10,8,0.2) 100%); opacity: 0; }}
    #{cid}-hero {{ position: absolute; left: {hx}px; top: 0; width: {hw}px; height: 1080px; overflow: hidden; box-shadow: {card_shadow}; {card_radius} }}
    #{cid}-hv {{ position: absolute; left: 0; top: 0; width: 100%; height: 100%; object-fit: cover; }}"""
        js.append(f'tl.to("#{cid}-bg", {{opacity: 0.55, duration: 0.4, ease: "power2.out"}}, 0);')
        js.append(f'tl.to("#{cid}-shade", {{opacity: 1, duration: 0.4, ease: "power2.out"}}, 0);')
        js.append(f'tl.to("#{cid}-hero", {{x: {r3(1150 - hx)}, duration: 0.5, ease: "expo.out"}}, 0.02);')
    js.append(f'tl.fromTo("#{cid}-a", {{opacity: 0, filter: "blur(6px)"}}, {{opacity: 1, filter: "blur(0px)", duration: 0.13, ease: "power2.out"}}, 0.1);')
    js.append(f'tl.fromTo("#{cid}-b", {{opacity: 0, filter: "blur(6px)"}}, {{opacity: 1, filter: "blur(0px)", duration: 0.13, ease: "power2.out"}}, 0.25);')
    js.append(f'tl.fromTo("#{cid}-sub", {{opacity: 0, filter: "blur(8px)"}}, {{opacity: 1, filter: "blur(0px)", duration: 0.18, ease: "power2.out"}}, 0.2);')
    js.append(f'tl.to(["#{cid}-a", "#{cid}-b", "#{cid}-sub"], {{opacity: 0, filter: "blur(10px)", duration: 0.16, ease: "power2.in", stagger: 0.04}}, {r3(S3D - 0.32)});')
    js.append(f'tl.to("#{cid}-flood", {{opacity: 1, duration: 0.36, ease: "power2.inOut"}}, {r3(S3D - 0.34)});')
    return f"""<template>
  <style>{FONTS}
    #root {{ position: absolute; inset: 0; background: {G}; overflow: hidden; }}{css}{css_text}
  </style>
  <div id="root" data-composition-id="{cid}" data-width="1920" data-height="1080">{body}{texts}
    <div id="{cid}-flood"></div>
  </div>
{timeline_script(cid, js)}
</template>
"""


# ---------------------------------------------------------------- end card: plucked string + brand lockup
def end_card(cid, P, D, plate):
    """Brand name rises out of a plucked string; English name, tagline (with [highlight]), services line."""
    A, INK, G = P["accent"], P["ink"], P["ground"]
    name = list(plain(P["name"]))
    fs = int(min(200, 1300 / max(1, len(name)) - 36))
    chars = "".join(f'<span id="{cid}-c{i}" class="{cid}-ch">{html.escape(c)}</span>' for i, c in enumerate(name))
    en = "".join(f"<span>{html.escape(c)}</span>" for c in P["en"] if c != " ") if P.get("en") else ""
    # tagline split into spans at punctuation so it lights up phrase by phrase
    tg, buf, parts = P.get("tagline", ""), "", []
    i = 0
    while i < len(tg):
        if tg[i] == "[":
            if buf: parts.append((buf, False)); buf = ""
            j = tg.index("]", i); parts.append((tg[i + 1:j], True)); i = j + 1; continue
        buf += tg[i]
        if tg[i] in "，,。.！!？?；;、 ": parts.append((buf, False)); buf = ""
        i += 1
    if buf: parts.append((buf, False))
    HLC = ' class="hl"'
    tag = "".join(f'<span{HLC if h else ""}>{html.escape(t)}</span>' for t, h in parts)
    js_chars = "\n".join(f'      tl.fromTo("#{cid}-c{i}", {{ y: 240 }}, {{ y: 0, duration: 0.9, ease: "expo.out" }}, {r3(0.12 + 0.1 * i)});' for i in range(len(name)))
    return f"""<template>
  <style>{FONTS}
    #root {{ position: absolute; inset: 0; background: {G}; overflow: hidden; }}
    #{cid}-bg {{ position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; object-fit: cover; opacity: 0; }}
    #{cid}-shade {{ position: absolute; inset: 0; background: radial-gradient(ellipse 1000px 520px at 960px 560px, rgba(12,10,8,0.55), rgba(12,10,8,0.95)); }}
    #{cid}-svg {{ position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; }}
    #{cid}-strglow {{ filter: blur(7px); }}
    #{cid}-mask {{ position: absolute; left: 0; width: 1920px; top: 352px; height: 240px; overflow: hidden; text-align: center; }}
    .{cid}-ch {{ display: inline-block; font-family: "XSong"; font-weight: 900; font-size: {fs}px; line-height: 240px; color: {INK}; margin: 0 18px; }}
    #{cid}-en {{ position: absolute; left: 0; width: 1920px; top: 622px; text-align: center; font-family: "Montserrat", sans-serif;
      font-weight: 600; font-size: 28px; letter-spacing: 1em; padding-left: 1em; color: #b8ab98; }}
    #{cid}-en span {{ display: inline-block; }}
    #{cid}-tag {{ position: absolute; left: 0; width: 1920px; top: 700px; text-align: center; font-family: "XHeiL"; font-weight: 400;
      font-size: 46px; letter-spacing: 0.16em; color: #efe6d8; }}
    #{cid}-tag span {{ display: inline-block; }}
    #{cid}-tag .hl {{ color: {A}; }}
    #{cid}-foot {{ position: absolute; left: 0; width: 1920px; top: 900px; text-align: center; font-family: "XHeiL"; font-weight: 400;
      font-size: 28px; letter-spacing: 0.24em; color: #7d7367; }}
  </style>
  <div id="root" data-composition-id="{cid}" data-width="1920" data-height="1080">
    <video id="{cid}-bg" class="clip" src="assets/v/{plate}" data-start="0" data-duration="{D}" data-track-index="0" muted playsinline></video>
    <div id="{cid}-shade" data-layout-ignore></div>
    <div id="{cid}-mask" data-layout-allow-overflow>{chars}</div>
    <svg id="{cid}-svg" viewBox="0 0 1920 1080" data-layout-ignore>
      <path id="{cid}-strglow" d="" fill="none" stroke="{A}" stroke-width="9" stroke-linecap="round" opacity="0.4" />
      <path id="{cid}-str" d="" fill="none" stroke="#f0dfc0" stroke-width="2.4" stroke-linecap="round" />
    </svg>
    <div id="{cid}-en">{en}</div>
    <div id="{cid}-tag">{tag}</div>
    <div id="{cid}-foot">{html.escape(P.get("foot", ""))}</div>
  </div>
  <script>
    (function () {{
      const D = {D}, X0 = 560, X1 = 1360, Y = 592;
      const P = {{ t: 0 }};
      const str = document.getElementById("{cid}-str"), glow = document.getElementById("{cid}-strglow");
      const eo = (x) => (x >= 1 ? 1 : 1 - Math.pow(2, -10 * x));
      function draw() {{
        const t = P.t, r = t <= 0 ? 0.004 : eo(Math.min(1, t / 0.42));
        const cx = (X0 + X1) / 2, hw = ((X1 - X0) / 2) * r, a = cx - hw, b = cx + hw;
        const tau = t - 0.1;
        let d = "";
        for (let i = 0; i <= 64; i++) {{
          const u = i / 64;
          let off = 0;
          if (tau > 0) {{
            const env = 30 * Math.exp(-3.4 * tau) * (1 - Math.exp(-tau / 0.025));
            const w = 2 * Math.PI * 6.2 * tau;
            off = env * (Math.sin(Math.PI * u) * Math.cos(w) + 0.3 * Math.sin(2 * Math.PI * u) * Math.cos(1.73 * w + 0.6));
          }}
          d += (i ? "L" : "M") + (a + (b - a) * u).toFixed(1) + "," + (Y + off * r).toFixed(1);
        }}
        str.setAttribute("d", d);
        glow.setAttribute("d", d);
        glow.setAttribute("opacity", (0.2 + (tau > 0 ? 0.7 * Math.exp(-2.4 * tau) : 0)).toFixed(3));
      }}
      const tl = gsap.timeline({{ paused: true }});
      tl.to(P, {{ t: D, duration: D, ease: "none", onUpdate: draw }}, 0);
      tl.to("#{cid}-bg", {{ opacity: 0.35, duration: 0.8, ease: "power2.out" }}, 0);
{js_chars}
      tl.fromTo("#{cid}-en span", {{ opacity: 0, filter: "blur(5px)" }}, {{ opacity: 1, filter: "blur(0px)", duration: 0.18, ease: "power2.out", stagger: 0.04 }}, 0.32);
      tl.fromTo("#{cid}-tag span", {{ opacity: 0, color: "#4a433b" }}, {{ opacity: 1, duration: 0.12, ease: "power1.out", stagger: 0.08 }}, 0.46);
      tl.to("#{cid}-tag span:not(.hl)", {{ color: "#efe6d8", duration: 0.4, ease: "power2.out", stagger: 0.08 }}, 0.5);
      tl.to("#{cid}-tag .hl", {{ color: "{A}", duration: 0.4, ease: "power2.out" }}, 0.66);
      tl.fromTo("#{cid}-foot", {{ opacity: 0, filter: "blur(8px)" }}, {{ opacity: 1, filter: "blur(0px)", duration: 0.2, ease: "power2.out" }}, 0.9);
      draw();
      window.__timelines["{cid}"] = tl;
    }})();
  </script>
</template>
"""


# ---------------------------------------------------------------- root
def index_html(P, hosts, sfx_html, note):
    hh = "\n".join(f"""      <div id="{h}" data-composition-id="{h}" data-composition-src="compositions/{h}.html"
        data-start="{r3(a)}" data-duration="{r3(b - a)}" data-track-index="{i + 1}" data-track-kind="graphics"
        data-width="1920" data-height="1080"></div>""" for i, (h, a, b) in enumerate(hosts))
    return f"""<!doctype html>
<html lang="zh-CN">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1920, height=1080" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <style>
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ margin: 0; width: 1920px; height: 1080px; overflow: hidden; background: {P["ground"]}; }}
      #root {{ position: relative; width: 100%; height: 100%; }}
      #ground {{ position: absolute; inset: 0; background: {P["ground"]}; }}
    </style>
  </head>
  <body>
    <!-- {html.escape(note)} -->
    <div id="root" data-composition-id="main" data-start="0" data-duration="{TOTAL}" data-width="1920" data-height="1080" data-motion-blur="on">
      <div id="ground"></div>
{hh}
      <audio id="music" class="clip" src="assets/music.m4a" data-start="0" data-duration="{TOTAL}" data-track-index="10" data-volume="1"></audio>
      {sfx_html}
    </div>
    <script>
      window.__timelines["main"] = gsap.timeline({{ paused: true }});
    </script>
  </body>
</html>
"""


def scaffold(out, name):
    os.makedirs(os.path.join(out, "compositions"), exist_ok=True)
    os.makedirs(os.path.join(out, "assets", "v"), exist_ok=True)
    sfx = os.path.join(out, "assets", "sfx")
    if not os.path.isdir(sfx):
        shutil.copytree(os.path.join(SKILL, "assets", "sfx"), sfx)
    shutil.copy(os.path.join(SKILL, "assets", "hyperframes.json"), os.path.join(out, "hyperframes.json"))
    json.dump({"id": name, "name": name}, open(os.path.join(out, "meta.json"), "w"))
    json.dump({"name": name, "private": True, "type": "module", "scripts": {
        "check": "npx --yes hyperframes@0.8.225 check", "render": "npx --yes hyperframes@0.8.225 render"}},
        open(os.path.join(out, "package.json"), "w"), indent=2)


def rgba(hexc, a):
    h = hexc.lstrip("#")
    if len(h) == 3: h = "".join(c * 2 for c in h)
    return f"rgba({int(h[0:2], 16)},{int(h[2:4], 16)},{int(h[4:6], 16)},{a})"
