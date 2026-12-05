"""Generate index.html from assets/timeline.json. One function per scene; shared tokens and helpers."""
import json

tl = json.load(open("assets/timeline.json"))
TOTAL = tl["duration"]
S = {s["id"]: s for s in tl["scenes"]}

js: list[str] = []


def rel(sid, line, offset=0.0):
    """Global time at which narration line `line` of scene `sid` starts."""
    return round(S[sid]["lines"][line]["start"] + offset, 3)


def at(sid, offset=0.0):
    return round(S[sid]["start"] + offset, 3)


def rise(sel, t, dur=0.8, y=34, stagger=0.0):
    js.append(
        f'tl.fromTo("{sel}",{{opacity:0,y:{y},filter:"blur(10px)"}},'
        f'{{opacity:1,y:0,filter:"blur(0px)",duration:{dur},ease:"power3.out",stagger:{stagger}}},{t});'
    )


def pop(sel, t, dur=0.6, stagger=0.0):
    js.append(
        f'tl.fromTo("{sel}",{{opacity:0,scale:0.6}},'
        f'{{opacity:1,scale:1,duration:{dur},ease:"back.out(1.8)",stagger:{stagger}}},{t});'
    )


def fade(sel, t, to=0, dur=0.4):
    js.append(f'tl.to("{sel}",{{opacity:{to},duration:{dur},ease:"power2.inOut"}},{t});')


def cam(sel, t, dur, scale, cx, cy, w, h, k=1.0):
    """Move a camera so that source point (cx, cy) sits as near the centre as the frame allows."""
    x = min(0, max(w - w * scale, w / 2 - cx * k * scale))
    y = min(0, max(h - h * scale, h / 2 - cy * k * scale))
    js.append(f'tl.to("{sel}",{{x:{x:.1f},y:{y:.1f},scale:{scale},duration:{dur},ease:"power3.inOut"}},{t});')


def video(vid, name, start, dur, media=0.0, rate=1.0):
    return (
        f'<video id="{vid}" src="assets/video/{name}.mp4" data-start="{start:.3f}" data-duration="{dur:.3f}" '
        f'data-media-start="{media}" data-playback-rate="{rate:.3f}" data-track-index="2" muted playsinline></video>'
    )


WW, WH = 1520, 855
K = WW / 1440


def window(wid, url, videos, left=200, top=40, w=WW, extra=""):
    h = round(w * 9 / 16)
    return (
        f'<div class="win" id="{wid}" style="left:{left}px;top:{top}px;width:{w}px">'
        f'<div class="bar"><i></i><i></i><i></i><span>{url}</span></div>'
        f'<div class="screen" style="height:{h}px"><div class="cam" id="{wid}-cam">{videos}</div></div>{extra}</div>'
    )


def enter_window(wid, sid):
    js.append(
        f'tl.fromTo("#{wid}",{{y:90,scale:0.93,opacity:0,rotationX:9}},'
        f'{{y:0,scale:1,opacity:1,rotationX:0,duration:1.1,ease:"expo.out"}},{at(sid, 0.05)});'
    )


def ring(rid, x, y, k, r=30, cls=""):
    d = r * 2
    return f'<b class="ring {cls}" id="{rid}" style="left:{x*k-r:.0f}px;top:{y*k-r:.0f}px;width:{d}px;height:{d}px"></b>'


def mosaic(mid, sid, dur):
    js.append(f'tl.fromTo("#{mid}",{{scale:1.22,x:-80,y:30}},{{scale:1.04,x:70,y:-30,duration:{dur},ease:"none"}},{at(sid)});')
    return f'<div class="mosaic" id="{mid}"></div><div class="veil"></div>'


def s_open():
    d = S["open"]["duration"]
    body = mosaic("m1", "open", d)
    letters = "".join(f"<span>{c}</span>" for c in "Pointbreak")
    body += (
        f'<div class="center"><div class="kicker" id="o-k">PIPE-NETWORK BENCHMARK FOR VISION MODELS</div>'
        f'<h1 class="pixel" id="o-t">{letters}</h1><div class="rule" id="o-r"></div>'
        f'<p class="lead" id="o-p">Find the exact point where each AI model breaks.</p></div>'
    )
    js.append('tl.fromTo("#o-t span",{y:28,scale:0.92},{y:0,scale:1,duration:0.8,ease:"back.out(1.8)",stagger:0.055},0);')
    js.append('tl.fromTo("#o-r",{scaleX:0},{scaleX:1,duration:1,ease:"expo.out"},1.1);')
    rise("#o-p", rel("open", 0, -0.1))
    js.append(f'tl.to("#open .center",{{scale:1.12,duration:0.6,ease:"power3.in"}},{at("open", d - 0.6)});')
    return body


def s_problem():
    dials = "".join(
        f'<div class="dial"><label>{n}</label><div class="track"><em class="knob" id="k{i}"></em></div></div>'
        for i, n in enumerate(["Size", "Clutter", "Image quality"])
    )
    body = (
        f'<div class="glow g1"></div>'
        f'<div class="col left"><h2 id="p-h1">Difficulty,<br><span class="dim">set by hand.</span></h2><div class="card" id="p-d">{dials}'
        f'<p class="note">hand-picked settings</p></div></div>'
        f'<div class="col right"><h2 id="p-h2">One number<br><span class="dim">comes out.</span></h2>'
        f'<div class="card big" id="p-n"><span class="mono" id="p-v">??%</span><p class="note">“accuracy”</p></div></div>'
        f'<div class="center ask" id="p-q"><h2 class="huge">Where does it<br><span class="grad">stop working?</span></h2></div>'
    )
    rise("#p-h1", rel("problem", 0, -0.2))
    rise("#p-d", rel("problem", 0, 0.2))
    rise("#p-h2", rel("problem", 0, 2.6))
    rise("#p-n", rel("problem", 0, 3.0))
    t = rel("problem", 1)
    for i, (a, b) in enumerate([(70, 360), (400, 130), (210, 460)]):
        js.append(f'tl.fromTo("#k{i}",{{x:{a}}},{{x:{b},duration:1.1,ease:"power2.inOut"}},{t + i*0.12});')
        js.append(f'tl.to("#k{i}",{{x:{(a+b)//2},duration:0.8,ease:"power2.inOut"}},{t + 1.2 + i*0.1});')
    for j, v in enumerate(["81%", "47%", "93%", "62%", "??%"]):
        js.append(f'tl.set("#p-v",{{textContent:"{v}"}},{t + 0.25 + j*0.4:.2f});')
    fade("#problem .col", rel("problem", 2, -0.3), 0.06, 0.5)
    rise("#p-q", rel("problem", 2, -0.1), 0.9, 60)
    return body


def s_solution():
    d = S["solution"]["duration"]
    v = video("v-home", "home", at("solution"), d, 2.3, (13.1 - 2.3) / d)
    body = '<div class="glow g2"></div>' + window("w-home", "pointbreak-five.vercel.app", v)
    enter_window("w-home", "solution")
    cam("#w-home-cam", rel("solution", 1), 2.2, 1.28, 600, 250, WW, WH, K)
    cam("#w-home-cam", rel("solution", 2, 0.4), 2.0, 1.0, 720, 405, WW, WH, K)
    return body


def s_task():
    k = 960 / 1024
    wet = {"F11": (569, 683), "F13": (796, 683), "F14": (454, 455), "F15": (113, 797), "F3": (227, 455),
           "F4": (113, 113), "F6": (227, 341), "F7": (569, 113), "F8": (909, 113), "F9": (796, 227)}
    rings = ring("r-src", 113, 570, k, 70)
    rings += "".join(ring(f"r-c{i}", x, y, k, 36, "red") for i, (x, y) in enumerate([(113, 284), (398, 341), (910, 398)]))
    rings += "".join(ring(f"r-w{i}", x, y, k, 30, "wet") for i, (x, y) in enumerate(wet.values()))
    H = round(910 * k)
    chips = "".join(f'<span class="chip wet">{n}</span>' for n in sorted(wet, key=lambda s: int(s[1:])))
    body = (
        f'<div class="glow g1"></div><div class="plate" id="t-plate" style="left:80px;top:60px;width:960px;height:{H}px">'
        f'<div class="cam" id="t-cam"><img src="assets/img/main.png" style="width:960px">{rings}</div></div>'
        f'<div class="side"><div class="kicker" id="t-k">REAL BENCHMARK TASK · 52 PIPES</div>'
        f'<h2 id="t-h">Which fixtures<br>receive water?</h2>'
        f'<div class="legend" id="t-l1"><i class="dot blue"></i>Water enters at SOURCE</div>'
        f'<div class="legend" id="t-l2"><i class="dot red"></i>Filled bowtie = closed valve</div>'
        f'<div class="card answer" id="t-a"><p class="note">Stored answer · graph reachability</p><div class="chips">{chips}</div></div>'
        f'<div class="legend strong" id="t-l3">No model writes the answer key.</div></div>'
    )
    js.append(f'tl.fromTo("#t-plate",{{x:-80,opacity:0,scale:0.95}},{{x:0,opacity:1,scale:1,duration:1,ease:"expo.out"}},{at("task",0.05)});')
    rise("#t-k", at("task", 0.3))
    rise("#t-h", at("task", 0.45))
    cam("#t-cam", rel("task", 0, 0.8), 1.2, 1.75, 150, 570, 960, H, k)
    pop("#r-src", rel("task", 0, 1.4))
    rise("#t-l1", rel("task", 0, 1.4))
    cam("#t-cam", rel("task", 1, -0.2), 1.0, 1.35, 500, 330, 960, H, k)
    pop("#r-c0,#r-c1,#r-c2", rel("task", 1, 0.4), 0.6, 0.35)
    rise("#t-l2", rel("task", 1, 0.3))
    cam("#t-cam", rel("task", 2, -0.3), 1.0, 1.0, 512, 455, 960, H, k)
    fade("#r-src,#r-c0,#r-c1,#r-c2", rel("task", 2, -0.2))
    rise("#t-a", rel("task", 2, 0.1))
    pop("#task .ring.wet", rel("task", 2, 0.6), 0.5, 0.16)
    pop("#task .chip", rel("task", 2, 0.6), 0.5, 0.16)
    rise("#t-l3", rel("task", 3))
    return body


def s_search():
    d = S["search"]["duration"]
    v = video("v-chart", "chart", at("search"), d, 0.2)
    dials = "".join(
        f'<div class="pill"><b>{n}</b><span class="mono">{r}</span></div>'
        for n, r in [("Pipe count", "8 → 80"), ("Crossing rate", "0 → 0.6"), ("Image degradation", "0 → 1")]
    )
    over = (
        f'<div class="dock" id="s-dials">{dials}</div>'
        f'<div class="dock" id="s-method"><div class="pill"><b>168 calls per model</b><span class="mono">48 Sobol · 96 adaptive · 24 held out</span></div></div>'
        f'<div class="dock" id="s-over"><div class="pill warn"><b>95% intervals overlap</b><span class="mono">no model ranking claimed</span></div>'
        f'<div class="pill"><b>Pipe count</b><span class="mono">the dial with a clear effect</span></div></div>'
    )
    body = '<div class="glow g2"></div>' + window("w-chart", "pointbreak-five.vercel.app · fitted accuracy by pipe count", v, extra=over)
    enter_window("w-chart", "search")
    cam("#w-chart-cam", at("search", 0.6), 1.6, 1.12, 700, 420, WW, WH, K)
    rise("#s-dials .pill", rel("search", 0, 0.8), 0.7, 40, 0.7)
    fade("#s-dials", rel("search", 1, -0.2))
    rise("#s-method", rel("search", 1))
    fade("#s-method", rel("search", 2, -0.3))
    cam("#w-chart-cam", rel("search", 2, -0.1), 1.5, 1.75, 1080, 340, WW, WH, K)
    cam("#w-chart-cam", rel("search", 3, -0.3), 1.5, 1.22, 640, 400, WW, WH, K)
    rise("#s-over .pill", rel("search", 3, 0.2), 0.7, 40, 2.4)
    return body


def s_bench():
    d = S["bench"]["duration"]
    v = video("v-bench", "bench", at("bench"), d, 0.0, 15.9 / d)
    tags = "".join(f'<div class="pill"><b>{a}</b><span class="mono">{b}</span></div>'
                   for a, b in [("Easy", "20 tasks"), ("Frontier", "20 + 20 twins"), ("Beyond", "20 tasks")])
    body = '<div class="glow g1"></div>' + window("w-bench", "pointbreak-five.vercel.app/benchmark", v, extra=f'<div class="dock" id="b-tags">{tags}</div>')
    enter_window("w-bench", "bench")
    rise("#b-tags .pill", rel("bench", 0, 1.8), 0.6, 40, 0.5)
    fade("#b-tags", rel("bench", 1, 0.6))
    cam("#w-bench-cam", at("bench", 1.2), 3.0, 1.14, 720, 440, WW, WH, K)
    cam("#w-bench-cam", at("bench", 9.2), 1.6, 1.06, 720, 460, WW, WH, K)
    return body


def s_twin():
    k = 780 / 1024
    H = round(910 * k)

    def panel(pid, img, left, title, extra):
        return (
            f'<div class="twinbox" id="{pid}" style="left:{left}px"><div class="ttl">{title}</div>'
            f'<div class="plate rel" style="width:780px;height:{H}px"><img src="assets/img/{img}.png" style="width:780px">{extra}</div></div>'
        )

    body = '<div class="glow g2"></div>'
    body += panel("tw-a", "main", 130, 'Original · <span class="mono">V1 closed</span>', ring("r-v1a", 683, 740, k, 44, "red"))
    body += panel("tw-b", "twin", 1010, 'Counterfactual twin · <span class="mono">V1 open</span>',
                  ring("r-v1b", 683, 740, k, 44, "wet") + ring("r-f10", 569, 797, k, 36, "wet fill"))
    body += (
        '<div class="reply" id="re-a" style="left:130px"><p class="note">GPT-6 Luna · parsed answer</p>'
        '<span class="mono">ANSWER: F15</span><em class="bad">✕ truth has 10 fixtures</em></div>'
        '<div class="reply" id="re-b" style="left:1010px"><p class="note">GPT-6 Luna · parsed answer</p>'
        '<span class="mono">ANSWER: F3, F4, F6–F11, F13–F15</span><em class="good">✓ exactly right, 11 fixtures</em></div>'
    )
    rise("#tw-a", at("twin", 0.1), 0.9, 60)
    rise("#tw-b", at("twin", 0.35), 0.9, 60)
    t = rel("twin", 1)
    pop("#r-v1a", t)
    pop("#r-v1b", t + 0.5)
    pop("#r-f10", t + 2.1)
    for s in ("#r-v1a", "#r-v1b", "#r-f10"):
        js.append(f'tl.to("{s}",{{scale:1.25,duration:0.35,yoyo:true,repeat:3,ease:"sine.inOut"}},{t + 2.8});')
    rise("#re-a", rel("twin", 2, 0.4))
    rise("#re-b", rel("twin", 3, 0.1))
    return body


def s_run():
    a, d = at("run"), S["run"]["duration"]
    vids = (
        video("v-runs", "runs", a, 13.4, 0.0)
        + video("v-review", "review", a + 13.4, 3.1, 1.3)
        + video("v-report", "report", a + 16.5, d - 16.5, 2.2)
    )
    badge = '<div class="badge" id="run-badge"><i></i>LOCAL REPLAY · recorded GPT-6 Luna answers · not a live account</div>'
    over = (
        '<div class="dock" id="ru-key"><div class="pill"><b>Your OpenRouter key</b><span class="mono">AES-256-GCM encrypted</span></div>'
        '<div class="pill"><b>Spend cap</b><span class="mono">run pauses at the limit</span></div></div>'
    )
    body = '<div class="glow g1"></div>' + window("w-run", "localhost · replay of the Pointbreak web app", vids, extra=over + badge)
    enter_window("w-run", "run")
    rise("#ru-key .pill", rel("run", 0, 1.8), 0.6, 40, 1.2)
    fade("#ru-key", rel("run", 1, -0.2))
    rise("#run-badge", at("run", 0.6))
    cam("#w-run-cam", rel("run", 1, 1.0), 1.4, 1.2, 720, 330, WW, WH, K)
    cam("#w-run-cam", rel("run", 2, 0.9), 1.4, 1.38, 480, 430, WW, WH, K)
    cam("#w-run-cam", at("run", 13.0), 0.4, 1.12, 720, 405, WW, WH, K)
    cam("#w-run-cam", at("run", 16.5), 1.0, 1.0, 720, 405, WW, WH, K)
    return body


def s_proof():
    d = S["proof"]["duration"]
    v = video("v-results", "results", at("proof"), d, 0.0, 21.9 / d)
    stats = [("80 / 80", "answers agree with an independent solver"), ("20 / 20", "scenes rebuild byte for byte"),
             ("8 / 8", "deliberately wrong solvers caught"), ("0%", "score on a blank image"),
             ("30 / 30", "Codex writing code over the scene as text")]
    cards = "".join(f'<div class="stat" id="st{i}"><b>{a}</b><span>{b}</span></div>' for i, (a, b) in enumerate(stats))
    body = (
        '<div class="glow g2"></div><h2 class="top" id="pr-h">Evidence you can <span class="grad">check.</span></h2>'
        + window("w-res", "pointbreak-five.vercel.app/results", v, left=60, top=190, w=1190)
        + f'<div class="stats">{cards}</div>'
    )
    enter_window("w-res", "proof")
    rise("#pr-h", at("proof", 0.2))
    for i, t in enumerate([rel("proof", 0, 2.0), rel("proof", 1, 0.1), rel("proof", 1, 2.6), rel("proof", 2), rel("proof", 3, 0.4)]):
        rise(f"#st{i}", t, 0.7, 30)
    js.append(f'tl.fromTo("#w-res-cam",{{scale:1}},{{scale:1.1,x:-60,duration:{d},ease:"none"}},{at("proof")});')
    return body


def s_tech():
    nodes = [("Generator", "seeded scenes + answers"), ("Harness", "model calls + cache"), ("Frontier search", "Sobol → adaptive fit"),
             ("Emitter", "tiers + twins"), ("Validators", "checks + report")]
    boxes = "".join(
        f'<div class="node" id="n{i}" style="left:{90 + i*362}px"><b>{a}</b><span class="mono">{b}</span></div>'
        for i, (a, b) in enumerate(nodes)
    )
    links = "".join(f'<path class="link" id="l{i}" d="M{382 + i*362} 380 H{452 + i*362}"/>' for i in range(4))
    loop = '<path class="link loop" id="loop" d="M960 308 C960 200 236 200 236 308"/>'
    body = (
        '<div class="glow g1"></div><h2 class="top" id="te-h">Under the hood</h2>'
        f'<svg class="wires" viewBox="0 0 1920 1080">{links}{loop}<path class="link drop" id="dr" d="M598 452 V540"/></svg>'
        f'<div class="looplbl mono" id="te-loop">next difficulty settings</div>{boxes}'
        '<div class="node cache" id="te-cache" style="left:420px"><b>SQLite response cache</b><span class="mono">record · replay · live</span></div>'
        '<div class="strip" id="te-docker" style="left:860px"><b>docker run pointbreak</b><span>replays every model call · no API key</span></div>'
        '<div class="row" id="te-web" style="top:735px"><label>Web app</label><span>Next.js 16</span><span>Supabase Auth + Postgres + RLS</span><span>Vercel</span></div>'
        '<div class="row" id="te-models" style="top:830px"><label>Models</label><span>Claude Haiku 5.5</span><span>GPT-6 Luna</span><span>GPT-5.3 Codex</span><span>via OpenRouter</span></div>'
    )
    rise("#te-h", at("tech", 0.15))
    for i in range(5):
        t = rel("tech", 0, 0.9 + i * 0.85)
        pop(f"#n{i}", t, 0.6)
        if i:
            js.append(f'tl.fromTo("#l{i-1}",{{strokeDashoffset:80,opacity:0}},{{strokeDashoffset:0,opacity:1,duration:0.4}},{t - 0.25});')
    js.append(f'tl.fromTo("#loop",{{strokeDashoffset:1200,opacity:0}},{{strokeDashoffset:0,opacity:1,duration:1.2,ease:"power2.inOut"}},{rel("tech",0,5.0)});')
    rise("#te-loop", rel("tech", 0, 5.6))
    t = rel("tech", 1)
    js.append(f'tl.fromTo("#dr",{{opacity:0}},{{opacity:1,duration:0.4}},{t});')
    rise("#te-cache", t + 0.1)
    rise("#te-docker", t + 1.4)
    rise("#te-web", rel("tech", 2, -0.1))
    rise("#te-models", rel("tech", 2, 1.2))
    return body


def s_close():
    d = S["close"]["duration"]
    body = mosaic("m2", "close", d)
    body += (
        '<div class="center"><h1 class="pixel" id="c-t">Pointbreak</h1>'
        '<p class="lead big" id="c-p">Find where the model breaks,<br><span class="grad">then check the proof.</span></p>'
        '<div class="url mono" id="c-u">pointbreak-five.vercel.app</div></div>'
    )
    rise("#c-t", at("close", 0.2), 1.1, 50)
    rise("#c-p", rel("close", 1, -0.1))
    pop("#c-u", rel("close", 1, 1.5), 0.7)
    js.append(f'tl.fromTo("#close .center",{{scale:0.97}},{{scale:1.04,duration:{d},ease:"none"}},{at("close")});')
    js.append(f'tl.to("#fade",{{opacity:1,duration:1.2}},{TOTAL - 1.25});')
    return body


SCENES = [s_open, s_problem, s_solution, s_task, s_search, s_bench, s_twin, s_run, s_proof, s_tech, s_close]

html_scenes = []
for fn, meta in zip(SCENES, tl["scenes"], strict=True):
    sid, a, d = meta["id"], meta["start"], meta["duration"]
    html_scenes.append(f'<section class="scene" id="{sid}">{fn()}</section>')
    if a:
        js.append(f'tl.fromTo("#{sid}",{{opacity:0}},{{opacity:1,duration:0.4,ease:"power2.out"}},{a});')
        js.append(f'tl.fromTo("#sweep",{{xPercent:-120,opacity:1}},{{xPercent:220,opacity:1,duration:0.9,ease:"power2.inOut",immediateRender:false}},{a - 0.4});')
    else:
        js.append('tl.set("#open",{opacity:1},0);')
    if sid != "close":
        fade(f"#{sid}", round(a + d - 0.32, 3), 0, 0.3)

captions = []
n = 0
for meta in tl["scenes"]:
    if meta["id"] in ("open", "close"):
        continue
    for line in meta["lines"]:
        captions.append(f'<div class="cap" id="cap{n}"><span>{line["text"]}</span></div>')
        js.append(f'tl.fromTo("#cap{n}",{{opacity:0,y:14}},{{opacity:1,y:0,duration:0.22,ease:"power2.out"}},{line["start"] - 0.08:.3f});')
        js.append(f'tl.to("#cap{n}",{{opacity:0,duration:0.16}},{line["end"] + 0.1:.3f});')
        n += 1

CSS = """
@font-face{font-family:Geist;src:url('assets/fonts/geist.woff2') format('woff2');font-weight:100 900}
@font-face{font-family:GeistMono;src:url('assets/fonts/geist-mono.woff2') format('woff2');font-weight:100 900}
@font-face{font-family:GeistPixel;src:url('assets/fonts/geist-pixel.woff2') format('woff2')}
*{margin:0;padding:0;box-sizing:border-box}
html,body{width:1920px;height:1080px;overflow:hidden;background:#08090a}
#root{width:100%;height:100%;position:relative;overflow:hidden;font-family:Geist;color:#f2f3f5}
.bg{position:absolute;inset:0;background:#08090a}
.scene{position:absolute;inset:0;overflow:hidden;opacity:0;perspective:1800px}
.mono{font-family:GeistMono;font-variant-numeric:tabular-nums}
.pixel{font-family:GeistPixel;font-weight:400}
.dim{color:#7b818b}
.grad{background:linear-gradient(95deg,#4cc2d6,#a99cf2 55%,#e8a84e);-webkit-background-clip:text;background-clip:text;color:transparent}
h2{font-size:64px;line-height:1.08;font-weight:600;letter-spacing:-0.03em}
h2.huge{font-size:132px}
h2.top{position:absolute;left:60px;top:62px;font-size:58px}
.kicker{font-family:GeistMono;font-size:22px;letter-spacing:.22em;color:#9da2ab}
.note{font-size:24px;color:#9da2ab}.reply .note{font-size:20px}
.center{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;gap:30px}
.glow{position:absolute;width:1300px;height:900px;border-radius:50%;pointer-events:none}
.g1{left:-380px;top:-420px;background:radial-gradient(closest-side,rgba(76,194,214,.17),rgba(76,194,214,0))}
.g2{right:-420px;bottom:-430px;background:radial-gradient(closest-side,rgba(232,168,78,.14),rgba(232,168,78,0))}
.mosaic{position:absolute;left:-320px;top:-228px;width:2560px;height:1536px;background:url('assets/img/mosaic.png') center/cover;opacity:.62}
.veil{position:absolute;inset:0;background:radial-gradient(ellipse at center,rgba(8,9,10,.96) 30%,rgba(8,9,10,.68) 62%,rgba(8,9,10,.25))}
h1.pixel{font-size:230px;line-height:1;letter-spacing:-0.01em}
h1 span{display:inline-block}
.rule{width:760px;height:3px;background:linear-gradient(90deg,#4cc2d6,#a99cf2,#e8a84e)}
.lead{font-size:46px;color:#d5d8de;line-height:1.3}
.lead.big{font-size:60px;font-weight:600;color:#f2f3f5}
.url{font-size:38px;border:1px solid rgba(242,243,245,.28);background:#111215;border-radius:999px;padding:20px 46px}
.col{position:absolute;top:170px;width:700px;display:flex;flex-direction:column;gap:46px}
.col.left{left:150px}.col.right{left:1070px}
.card{background:linear-gradient(180deg,#141518,#0e0f11);border:1px solid rgba(242,243,245,.1);border-radius:22px;padding:40px;box-shadow:0 40px 90px rgba(0,0,0,.55)}
.dial{margin-bottom:34px}.dial label{display:block;font-size:26px;margin-bottom:14px}
.track{height:8px;background:#26282d;border-radius:8px;position:relative;width:560px}
.knob{position:absolute;left:0;top:-13px;width:34px;height:34px;border-radius:50%;background:#f2f3f5}
.card.big{height:408px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:12px}
.card.big .mono{font-size:200px;font-weight:500;letter-spacing:-.05em}
.ask{background:radial-gradient(ellipse at center,rgba(8,9,10,.94) 35%,rgba(8,9,10,0) 75%);padding-bottom:60px}
.win{position:absolute;border-radius:16px;overflow:hidden;border:1px solid rgba(242,243,245,.17);background:#0e0f11;box-shadow:0 50px 120px rgba(0,0,0,.7),0 0 90px rgba(76,194,214,.07)}
.bar{height:42px;display:flex;align-items:center;gap:9px;padding:0 18px;background:#141518;border-bottom:1px solid rgba(242,243,245,.08)}
.bar i{width:12px;height:12px;border-radius:50%;background:#33363d}
.bar span{margin:0 auto;font-family:GeistMono;font-size:17px;color:#9da2ab;padding-right:60px}
.screen{position:relative;overflow:hidden;background:#08090a}
.cam{position:absolute;left:0;top:0;width:100%;height:100%;transform-origin:0 0}
.cam video{position:absolute;left:0;top:0;width:100%;height:100%;object-fit:cover}
.dock{position:absolute;left:0;right:0;bottom:30px;display:flex;justify-content:center;gap:22px}
#ru-key.dock{bottom:96px}.pill{background:rgba(20,21,24,.96);border:1px solid rgba(242,243,245,.2);border-radius:16px;padding:18px 30px;display:flex;flex-direction:column;gap:6px;box-shadow:0 20px 50px rgba(0,0,0,.6)}
.pill b{font-size:30px;font-weight:600}.pill span{font-size:24px;color:#a9aeb7}
.pill.warn{border-color:rgba(232,168,78,.7)}
.badge{position:absolute;right:20px;bottom:16px;z-index:3;display:flex;align-items:center;gap:12px;background:#2a2110;border:1px solid #e8a84e;color:#ffd595;font-family:GeistMono;font-size:22px;border-radius:999px;padding:11px 22px}
.badge i{width:10px;height:10px;border-radius:50%;background:#e8a84e}
.plate{position:absolute;overflow:hidden;border-radius:18px;background:#f4ede9;box-shadow:0 50px 110px rgba(0,0,0,.65)}
.plate.rel{position:relative}
.plate img{display:block}
.plate .cam{width:960px}
.ring{position:absolute;display:block;border-radius:50%;border:5px solid #1486a0;opacity:0}
.ring.red{border-color:#d9482f}
.ring.wet{border-color:#0d93b3;background:rgba(40,180,214,.28)}
.ring.fill{background:rgba(40,180,214,.45)}
.side{position:absolute;left:1120px;top:100px;width:730px;display:flex;flex-direction:column;gap:30px}
.legend{display:flex;align-items:center;gap:16px;font-size:30px;color:#d5d8de}
.legend.strong{font-size:36px;font-weight:600;color:#f2f3f5}
.dot{width:20px;height:20px;border-radius:50%}.dot.blue{background:#4cc2d6}.dot.red{background:#e5735f}
.card.answer{padding:30px;display:flex;flex-direction:column;gap:20px}
.chips{display:flex;flex-wrap:wrap;gap:12px}
.chip{font-family:GeistMono;font-size:27px;padding:10px 18px;border-radius:10px;background:rgba(76,194,214,.16);border:1px solid rgba(76,194,214,.55);color:#b8eef8}
.twinbox{position:absolute;top:44px}
.ttl{font-size:32px;font-weight:600;margin-bottom:18px}.ttl .mono{font-size:26px;color:#9da2ab}
.reply{position:absolute;top:808px;width:780px;background:rgba(14,15,17,.97);border:1px solid rgba(242,243,245,.2);border-radius:16px;padding:12px 28px;display:flex;flex-direction:column;gap:3px;box-shadow:0 30px 70px rgba(0,0,0,.6)}
.reply .mono{font-size:28px}.reply em{font-style:normal;font-size:26px;font-weight:600}
.bad{color:#ef8a76}.good{color:#74d8ab}
.stats{position:absolute;left:1300px;top:190px;width:560px;display:flex;flex-direction:column;gap:16px}
.stat{background:linear-gradient(90deg,#16181c,#0e0f11);border:1px solid rgba(242,243,245,.11);border-left:4px solid #4cc2d6;border-radius:14px;padding:14px 26px;height:122px;display:flex;flex-direction:column;justify-content:center}
.stat b{font-family:GeistMono;font-size:48px;font-weight:500}.stat span{font-size:25px;color:#a9aeb7}
.wires{position:absolute;inset:0}
.link{fill:none;stroke:#4cc2d6;stroke-width:3;stroke-dasharray:80}
.link.loop{stroke:#e8a84e;stroke-dasharray:1200}
.link.drop{stroke-dasharray:8 8}
.looplbl{position:absolute;left:300px;width:600px;top:190px;text-align:center;font-size:21px;color:#e8a84e}
.node{position:absolute;top:310px;width:292px;height:142px;border-radius:18px;background:linear-gradient(180deg,#17191d,#0f1012);border:1px solid rgba(242,243,245,.15);display:flex;flex-direction:column;align-items:center;justify-content:center;gap:12px;box-shadow:0 30px 60px rgba(0,0,0,.5)}
.node b{font-size:29px;font-weight:600}.node span{font-size:19px;color:#9da2ab}
.node.cache{top:540px;width:360px;height:126px}
.strip{position:absolute;top:540px;width:960px;height:126px;border-radius:18px;border:1px dashed rgba(76,194,214,.55);display:flex;align-items:center;gap:34px;padding:0 38px}
.strip b{font-family:GeistMono;font-size:30px;font-weight:500;color:#b8eef8}.strip span{font-size:24px;color:#c3c7ce}
.row{position:absolute;left:90px;display:flex;align-items:center;gap:18px}
.row label{width:150px;font-family:GeistMono;font-size:20px;color:#7b818b;letter-spacing:.14em;text-transform:uppercase}
.row span{font-size:25px;padding:14px 26px;border-radius:999px;background:#141518;border:1px solid rgba(242,243,245,.13)}
.cap{position:absolute;left:0;right:0;bottom:28px;display:flex;justify-content:center;opacity:0}
.cap span{font-size:32px;line-height:1.3;background:rgba(5,6,7,.9);border:1px solid rgba(242,243,245,.12);border-radius:12px;padding:11px 26px;max-width:1700px;text-align:center}
#sweep{position:absolute;top:0;bottom:0;left:0;width:900px;opacity:0;pointer-events:none;background:linear-gradient(100deg,rgba(76,194,214,0),rgba(76,194,214,.09) 45%,rgba(169,156,242,.12) 55%,rgba(232,168,78,0))}
#fade{position:absolute;inset:0;background:#000;opacity:0;pointer-events:none}
#progress{position:absolute;left:0;bottom:0;height:4px;width:100%;transform-origin:0 50%;background:linear-gradient(90deg,#4cc2d6,#a99cf2,#e8a84e)}
"""

js.append(f'tl.fromTo("#progress",{{scaleX:0}},{{scaleX:1,duration:{TOTAL},ease:"none"}},0);')

html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=1920, height=1080">
<script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
<style>{CSS}</style>
</head>
<body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{TOTAL}" data-width="1920" data-height="1080">
<div class="bg"></div>
{chr(10).join(html_scenes)}
<div id="sweep"></div>
{chr(10).join(captions)}
<div id="progress"></div>
<div id="fade"></div>
<audio id="mix" src="assets/mix.wav" data-start="0" data-duration="{TOTAL}" data-track-index="9" data-volume="1"></audio>
</div>
<script>
const tl = gsap.timeline({{ paused: true }});
{chr(10).join(js)}
window.__timelines["main"] = tl;
tl.seek(0);
</script>
</body>
</html>
"""
open("index.html", "w").write(html)
print("index.html", len(html), "bytes,", TOTAL, "s")
