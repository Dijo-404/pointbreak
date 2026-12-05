#!/usr/bin/env bash
# Records the UI clips. Public pages: live site, signed out. Run screens: local replay server on :3111.
set -u
cd "$(dirname "$0")/.."
export AGENT_BROWSER_SESSION=pbrec
B=https://pointbreak-five.vercel.app
L=http://localhost:3111/app/runs/11111111-1111-4111-8111-111111111111
ab() { agent-browser "$@" >/dev/null; }
nap() { ab wait "$1"; }
glide() { # glide <y-expression> <ms>
  ab eval "new Promise(r=>{const s=scrollY,e=($1),t0=performance.now();(function f(t){const p=Math.min(1,Math.max(0,(t-t0)/$2)),k=p<.5?4*p*p*p:1-Math.pow(-2*p+2,3)/2;window.scrollTo({top:s+(e-s)*k,behavior:'instant'});p<1?requestAnimationFrame(f):r()})(t0)})"
}
top_of() { echo "document.getElementById('$1').getBoundingClientRect().top+scrollY-110"; }
btn() { ab eval "[...document.querySelectorAll('button')].find(b=>b.textContent.trim()==='$1').click()"; }
mkdir -p clips
ONLY=" $* "
want() { [[ "$ONLY" == "  " || "$ONLY" == *" $1 "* ]]; }
ab set viewport 1440 810 2

want home && {
ab open about:blank
ab record start clips/home.webm $B/ --fps 24
nap 9000; glide 120 2500; nap 1500
ab record stop
}

want chart && {
ab open $B/; nap 5000; glide 420 10; nap 1500
ab record start clips/chart.webm --fps 24
nap 4200; btn "Clean render"; nap 3000; btn "Full degradation"; nap 16000
ab record stop
}

want mosaic && {
ab record start clips/mosaic.webm --fps 24
glide "$(top_of mosaic)" 2500; nap 1200; glide "scrollY+420" 3000; nap 1500
ab record stop
}

want bench && {
ab open $B/benchmark; nap 4000; glide 330 10; nap 800
ab record start clips/bench.webm --fps 24
nap 1500; btn "Easy"; nap 1800; btn "Beyond"; nap 1800; btn "Frontier"; nap 1500; glide 560 1200
nap 1200; ab eval "document.querySelector('a[href*=\"task=8c96b44097dc32c8\"]').click()"; nap 3000; glide "scrollY+260" 1500; nap 2000
ab record stop
}

want results && {
ab open $B/results; nap 4000
ab record start clips/results.webm --fps 24
nap 2000; glide 520 2500; nap 2000
for h in Ablation Validators Calibration; do
  glide "[...document.querySelectorAll('h2')].find(x=>x.textContent.trim().startsWith('$h')).getBoundingClientRect().top+scrollY-100" 1800; nap 3200
done
ab record stop
}

want runs && {
ab open http://localhost:3111/app; nap 3000
ab record start clips/runs.webm --fps 24
nap 2200; ab eval "document.querySelector('table a[href*=\"/app/runs/1111\"]').click()"; nap 3500; glide 430 1500; nap 2000
glide "[...document.querySelectorAll('p,h2,h3,span,div')].find(e=>e.childElementCount===0&&e.textContent.trim()==='Twin consistency').getBoundingClientRect().top+scrollY-300" 1500; nap 3500
ab record stop
}

want review && {
ab open $L; nap 3500; glide "[...document.querySelectorAll('h2')].find(x=>x.textContent.trim()==='Tasks').getBoundingClientRect().top+scrollY-90" 10; nap 1500
ab record start clips/review.webm --fps 24
nap 1500; ab eval "[...document.querySelectorAll('table button')].find(b=>b.textContent.trim()==='8c96b44097dc32c8').click()"; nap 4000
ab eval "const d=document.querySelector('dialog[open],[role=dialog]');const s=[d,...d.querySelectorAll('*')].find(e=>e.scrollHeight>e.clientHeight+50&&/auto|scroll/.test(getComputedStyle(e).overflowY));s&&s.scrollTo({top:420,behavior:'smooth'})"
nap 3000
ab record stop
}

want report && {
ab open $L/report; nap 3500
ab record start clips/report.webm --fps 24
nap 2500; glide 300 2000; nap 2500
ab record stop

}
agent-browser close >/dev/null