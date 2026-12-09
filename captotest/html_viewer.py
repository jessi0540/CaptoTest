"""Plantilla del reporte HTML con visor de capturas integrado (un solo archivo, sin conexión)."""

HTML_TEMPLATE = """<!doctype html>
<html lang="@@LANG@@" data-theme="@@THEME@@"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>@@NAME@@ — CaptoTest</title>
<style>
:root{--ink:#142b46;--muted:#53677f;--line:#ced8e6;--brand:#235bb8;--bg:#f2f5fa;--card:#fff;--chip:#e6eefb;--chipfg:#194887;--thumb:#dde5ef;--tagbg:#fde8d4;--tagfg:#814000}
html[data-theme="dark"]{--ink:#edf3fc;--muted:#b2c2d6;--line:#42546c;--brand:#a7c7ff;--bg:#111b2b;--card:#1b293c;--chip:#283a54;--chipfg:#d2e3ff;--thumb:#22334b;--tagbg:#4a3519;--tagfg:#ffc680;color-scheme:dark}
@media(prefers-color-scheme:dark){html[data-theme="auto"]{--ink:#edf3fc;--muted:#b2c2d6;--line:#42546c;--brand:#a7c7ff;--bg:#111b2b;--card:#1b293c;--chip:#283a54;--chipfg:#d2e3ff;--thumb:#22334b;--tagbg:#4a3519;--tagfg:#ffc680;color-scheme:dark}}
.top{display:flex;justify-content:space-between;align-items:center;gap:1rem}
.theme{background:rgba(255,255,255,.18);color:#fff;border:1px solid rgba(255,255,255,.4);border-radius:999px;padding:.2rem .8rem;font:inherit;cursor:pointer}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 "Segoe UI",Arial,sans-serif}
.top{background:linear-gradient(120deg,#102642,#235bb8);color:#fff;padding:.8rem 1.5rem;font-size:.85rem;letter-spacing:.02em}
.hero{background:var(--card);border-bottom:1px solid var(--line);padding:2rem 1.5rem}
.wrap{max-width:1100px;margin:0 auto}
.hero small{color:var(--brand);font-weight:700;text-transform:uppercase;letter-spacing:.08em}
h1{margin:.2rem 0 .6rem;font-size:1.9rem}
.chips span{display:inline-block;margin:0 .5rem .4rem 0;padding:.2rem .7rem;border-radius:999px;background:var(--chip);color:var(--chipfg);font-size:.85rem;font-weight:600}
main{padding:1.5rem}
section{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:1.4rem 1.6rem;margin-bottom:1.4rem;box-shadow:0 6px 24px rgba(15,39,66,.07)}
h2{margin:.1rem 0 1rem;font-size:1.15rem;color:var(--brand)}
table{border-collapse:collapse;width:100%}
th,td{padding:.5rem .6rem;text-align:left;vertical-align:top;border-bottom:1px solid var(--line)}
td{white-space:pre-wrap}
th{width:28%;color:var(--muted);font-weight:600}
.gallery{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:1rem}
figure{margin:0;border:1px solid var(--line);border-radius:10px;overflow:hidden;background:var(--card);cursor:zoom-in;transition:.15s}
figure:hover,figure:focus-within{box-shadow:0 4px 14px rgba(15,39,66,.18);outline:2px solid var(--brand);transform:translateY(-2px)}
:focus-visible{outline:3px solid var(--brand);outline-offset:3px}
.capture-button{display:block;width:100%;padding:0;border:0;background:none;cursor:zoom-in}
figure img{display:block;width:100%;height:190px;object-fit:cover;object-position:top;background:var(--thumb)}
figcaption{padding:.6rem .8rem;font-size:.9rem;color:var(--muted)}
figcaption a{color:var(--brand);cursor:pointer}
.tag{background:var(--tagbg);color:var(--tagfg);border-radius:6px;padding:0 .4rem;font-size:.75rem;font-weight:700}
footer{text-align:center;color:var(--muted);font-size:.85rem;padding:1rem 1rem 2rem}
.footer-image{max-width:100px;max-height:32px;vertical-align:middle;margin-right:.6rem}
#viewer{position:fixed;inset:0;background:rgba(7,18,32,.94);display:none;flex-direction:column;z-index:10}
#viewer.open{display:flex}
#bar{display:flex;gap:.5rem;align-items:center;padding:.6rem 1rem;color:#fff}
#bar .grow{flex:1;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
#bar button{background:#1d5fa8;color:#fff;border:0;border-radius:8px;padding:.45rem .9rem;font:inherit;cursor:pointer}
#bar button:hover{background:#2a77cc}
#bar button[aria-pressed="true"]{outline:2px solid #fff;outline-offset:2px}
#stage{flex:1;min-height:0;overflow:auto;display:flex;align-items:center;justify-content:center;padding:1rem}
#stage img{max-width:100%;max-height:100%;border-radius:6px;background:#fff}
#stage.zoom{align-items:flex-start;justify-content:flex-start}
#stage.zoom img{max-width:none;max-height:none}
#stage img.slide-h-next{animation:slide-h-next .25s ease-out}
#stage img.slide-h-prev{animation:slide-h-prev .25s ease-out}
#stage img.slide-v-next{animation:slide-v-next .25s ease-out}
#stage img.slide-v-prev{animation:slide-v-prev .25s ease-out}
@keyframes slide-h-next{from{transform:translateX(10%);opacity:.4}to{transform:translateX(0);opacity:1}}
@keyframes slide-h-prev{from{transform:translateX(-10%);opacity:.4}to{transform:translateX(0);opacity:1}}
@keyframes slide-v-next{from{transform:translateY(10%);opacity:.4}to{transform:translateY(0);opacity:1}}
@keyframes slide-v-prev{from{transform:translateY(-10%);opacity:.4}to{transform:translateY(0);opacity:1}}
@media(prefers-reduced-motion:reduce){#stage img{animation:none!important}figure{transition:none}}
#note{color:#dbe7f5;text-align:center;padding:.6rem 1rem 1rem}
@media(max-width:700px){#bar{flex-wrap:wrap}#bar .grow{min-width:100%;order:-1}}
@media print{.top,#viewer{display:none!important}.gallery{display:block}figure{break-inside:avoid;margin-bottom:1rem}figure img{height:auto}body{background:#fff;color:#000}.theme{display:none}}
</style></head><body>
<div class="top">@@HEADER@@<button id="theme" type="button" class="theme">@@DARK_LABEL@@</button></div>
<div class="hero"><div class="wrap"><small>@@TITLE@@</small><h1>@@NAME@@</h1>
<div class="chips">@@RESULT_CHIP@@<span>@@COUNT@@ @@CAPTURES_LABEL@@</span></div></div></div>
<main class="wrap">
<section><h2>@@DATA_LABEL@@</h2><table>@@METADATA@@</table></section>
<section><h2>@@EVIDENCE_LABEL@@</h2>
<p style="color:var(--muted);margin-top:-.4rem">@@VIEWER_INSTRUCTIONS@@</p>
<div class="gallery" id="gallery">@@FIGURES@@</div></section>
</main>
<footer>@@FOOTER_IMAGE@@@@FOOTER@@</footer>
<div id="viewer" aria-modal="true" role="dialog">
<div id="bar"><button id="prev" type="button">← @@PREVIOUS@@</button><button id="next" type="button">@@NEXT@@ →</button>
<span class="grow" id="counter"></span><button id="zoom" type="button">@@ZOOM@@</button>
<button id="horizontal" type="button" aria-pressed="true">@@HORIZONTAL@@</button>
<button id="vertical" type="button" aria-pressed="false">@@VERTICAL@@</button>
<button id="close" type="button">@@CLOSE@@ (Esc)</button></div>
<div id="stage"><img id="big" alt=""></div><div id="note"></div></div>
<script>
(function(){
var root=document.documentElement,themeButton=document.getElementById("theme");
var media=window.matchMedia("(prefers-color-scheme: dark)");
function effectiveTheme(){var current=root.getAttribute("data-theme");return current==="auto"?(media.matches?"dark":"light"):current;}
function updateThemeLabel(){themeButton.textContent=effectiveTheme()==="dark"?@@LIGHT_JSON@@:@@DARK_JSON@@;}
try{var stored=localStorage.getItem("captotest-report-theme")||localStorage.getItem("testtrace-report-theme");if(stored==="light"||stored==="dark")root.setAttribute("data-theme",stored);}catch(error){console.warn("Could not load the saved report theme.",error);}
themeButton.onclick=function(){var next=effectiveTheme()==="dark"?"light":"dark";root.setAttribute("data-theme",next);try{localStorage.setItem("captotest-report-theme",next);}catch(error){console.warn("Could not save the report theme.",error);}updateThemeLabel();};
if(media.addEventListener)media.addEventListener("change",updateThemeLabel);
updateThemeLabel();
var figs=[].slice.call(document.querySelectorAll("#gallery figure")),at=0,axis="h";
var v=document.getElementById("viewer"),big=document.getElementById("big"),st=document.getElementById("stage");
function show(i,direction){if(!figs.length)return;at=(i+figs.length)%figs.length;var f=figs[at];
big.src=f.querySelector("img").src;big.alt=f.querySelector("img").alt;st.classList.remove("zoom");
big.className="";if(direction){void big.offsetWidth;big.className="slide-"+axis+"-"+(direction>0?"next":"prev");}
document.getElementById("counter").textContent=@@CAPTURE_JSON@@+" "+(at+1)+" "+@@OF_JSON@@+" "+figs.length;
document.getElementById("note").textContent=f.querySelector("figcaption").textContent;}
function open(i){show(i);v.classList.add("open");document.getElementById("close").focus();}
function close(){v.classList.remove("open");if(figs[at])figs[at].querySelector(".capture-button").focus();}
function setAxis(value){axis=value;document.getElementById("horizontal").setAttribute("aria-pressed",value==="h");
document.getElementById("vertical").setAttribute("aria-pressed",value==="v");}
figs.forEach(function(f,i){f.addEventListener("click",function(e){if(!e.target.closest("a"))open(i);});});
document.getElementById("prev").onclick=function(){show(at-1,-1);};
document.getElementById("next").onclick=function(){show(at+1,1);};
document.getElementById("horizontal").onclick=function(){setAxis("h");};
document.getElementById("vertical").onclick=function(){setAxis("v");};
document.getElementById("close").onclick=close;
document.getElementById("zoom").onclick=function(){st.classList.toggle("zoom");};
v.addEventListener("click",function(e){if(e.target===v||e.target===st)close();});
document.addEventListener("keydown",function(e){if(!v.classList.contains("open"))return;
if(e.key==="Escape")close();else if(e.key==="ArrowLeft"||e.key==="ArrowUp"){e.preventDefault();show(at-1,-1);}
else if(e.key==="ArrowRight"||e.key==="ArrowDown"){e.preventDefault();show(at+1,1);}
else if(e.key==="+"||e.key==="=")st.classList.add("zoom");else if(e.key==="-")st.classList.remove("zoom");});
})();
</script></body></html>"""
