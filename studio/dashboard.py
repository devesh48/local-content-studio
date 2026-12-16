"""Dashboard HTML/JS served at http://127.0.0.1:8765/ (v0.5).

FFmpeg Studio Local — built by Devesh. Layout follows the Gemini TSX
reference (56px header, 224px nav rail, preview viewport + waveform
timeline + transport, contextual inspector, clip deck, queue table,
toasts, CLI drawer) translated to plain offline HTML/CSS/JS with its
own identity: deep charcoal/navy, electric cyan->violet gradient
accents, subtle glows, terminal-style CLI drawer. All v0.4 behaviour
and element IDs are preserved; the CLI drawer is editable and can run
the command via POST /api/cli-run (ffmpeg-only, input/ -> output/).
"""
import json
from .explainer import SAMPLE

DASHBOARD = """<!doctype html><html lang=en><head><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1">
<title>FFmpeg Studio Local</title><style>
:root{--bg:#0B0E14;--panel:#121721;--panel2:#151B27;--inset:#0E131C;--deep:#07090D;
--border:#263042;--text:#E6EDF7;--muted:#9FB0C3;--cyan:#06B6D4;--cyan2:#22D3EE;
--violet:#8B5CF6;--emerald:#34D399;--rose:#FB7185;--amber:#FBBF24;
--grad:linear-gradient(120deg,#0E7490,#6D28D9);--gradBright:linear-gradient(120deg,#06B6D4,#7C3AED)}
*{box-sizing:border-box}
body{background:var(--bg);color:var(--text);font-family:"Segoe UI",system-ui,-apple-system,sans-serif;margin:0;
background-image:radial-gradient(900px 420px at 18% -120px,rgba(6,182,212,.10),transparent 60%),
radial-gradient(900px 420px at 88% -140px,rgba(124,58,237,.10),transparent 60%);background-attachment:fixed}
::selection{background:rgba(6,182,212,.35)}
h1{margin:0;font-size:20px}h2{margin:0 0 6px;font-size:16px}h3{font-size:14px}
.sub,.hint{color:var(--muted);font-size:13px}.hint{line-height:1.5}
a{color:var(--cyan2)}
/* header */
header{height:56px;background:rgba(18,23,33,.94);border-bottom:1px solid var(--border);
padding:0 16px;display:flex;align-items:center;justify-content:space-between;gap:12px;
position:sticky;top:0;z-index:60;backdrop-filter:blur(8px)}
.brandWrap{display:flex;align-items:center;gap:11px;min-width:0}
.logo{width:32px;height:32px;border-radius:9px;background:var(--gradBright);flex:0 0 auto;
display:flex;align-items:center;justify-content:center;box-shadow:0 4px 16px rgba(6,182,212,.30)}
.brandName{font-weight:700;font-size:16px;letter-spacing:-.01em;white-space:nowrap}
.brandName .local{color:var(--cyan2)}
.brandBy{color:var(--muted);font-size:11px;white-space:nowrap}
.pill{display:inline-flex;align-items:center;gap:6px;padding:3px 10px;border-radius:99px;
font-size:11px;font-weight:600;white-space:nowrap}
.pillLocal{background:rgba(52,211,153,.10);color:var(--emerald);border:1px solid rgba(52,211,153,.30)}
.pillLocal .dot{width:6px;height:6px;border-radius:50%;background:var(--emerald);animation:pulse 1.8s infinite}
@keyframes pulse{0%,100%{opacity:1}50%{opacity:.35}}
.headRight{display:flex;align-items:center;gap:10px;min-width:0}
#activeFilePill{font-family:Consolas,"Cascadia Mono",monospace;font-size:12px;color:var(--muted);
background:var(--bg);border:1px solid var(--border);border-radius:9px;padding:7px 12px;
max-width:380px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.btnUpload{display:inline-flex;align-items:center;gap:8px;background:var(--cyan);color:#082F3A;
border:0;border-radius:9px;padding:8px 14px;font-weight:700;font-size:13px;cursor:pointer;
box-shadow:0 4px 14px rgba(6,182,212,.25);margin:0}
.btnUpload:hover{background:var(--cyan2)}
#cliToggle{display:inline-flex;align-items:center;gap:8px;background:#1A2230;color:var(--text);
border:1px solid var(--border);border-radius:9px;padding:8px 13px;font-size:13px;font-weight:600;cursor:pointer;margin:0}
#cliToggle .term{font-family:Consolas,monospace;color:#C4B5FD}
#cliToggle.open{background:rgba(139,92,246,.20);border-color:var(--violet);color:#EDE9FE;
box-shadow:0 0 0 1px rgba(139,92,246,.35),0 4px 18px rgba(124,58,237,.25)}
#logsToggle{display:inline-flex;align-items:center;gap:8px;background:#1A2230;color:var(--text);
border:1px solid var(--border);border-radius:9px;padding:8px 13px;font-size:13px;font-weight:600;cursor:pointer;margin:0;position:relative}
#logsToggle.open{background:rgba(6,182,212,.18);border-color:var(--cyan);color:#E0F7FA;
box-shadow:0 0 0 1px rgba(6,182,212,.35),0 4px 18px rgba(6,182,212,.22)}
#logBadge{display:none;min-width:18px;height:18px;padding:0 5px;border-radius:99px;background:var(--rose);
color:#2A0A12;font-size:11px;font-weight:800;line-height:18px;text-align:center}
#logPanel{background:var(--inset);border-bottom:1px solid rgba(6,182,212,.55);
box-shadow:0 10px 34px rgba(6,182,212,.16);padding:14px 16px}
.logTitle{font-size:13px;font-weight:700;color:#A5F3FC;display:flex;align-items:center;gap:9px}
#logBody{font-family:Consolas,"Cascadia Mono",monospace;font-size:12.5px;line-height:1.6;
background:var(--deep);color:#C7D2E4;border:1px solid var(--border);border-radius:11px;
padding:13px 14px;max-height:320px;overflow:auto;white-space:pre-wrap;word-break:break-word}
.logEntry{padding:2px 0;border-bottom:1px solid rgba(38,48,66,.45)}
.logEntry:last-child{border-bottom:0}
.logTime{color:#5EEAD4;margin-right:8px}
.logEntry.err{color:#FDA4AF}
/* CLI drawer */
#cliPanel{background:var(--inset);border-bottom:1px solid rgba(139,92,246,.55);
box-shadow:0 10px 34px rgba(124,58,237,.18);padding:14px 16px}
.cliInner{max-width:1500px;margin:0 auto}
.cliHead{display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap;margin-bottom:9px}
.cliTitle{font-size:13px;font-weight:700;color:#C4B5FD;display:flex;align-items:center;gap:9px}
.cliPrompt{font-family:Consolas,monospace;font-size:11px;color:#5EEAD4;font-weight:400}
#cliEdited{background:rgba(251,191,36,.14);color:var(--amber);border:1px solid rgba(251,191,36,.4)}
.cliBtns{display:flex;gap:8px;align-items:center;flex-wrap:wrap}
#cliText{font-family:Consolas,"Cascadia Mono",monospace;font-size:12.5px;line-height:1.6;
background:var(--deep);color:#6EE7B7;border:1px solid var(--border);border-radius:11px;
padding:13px 14px;width:100%;min-height:92px;resize:vertical;white-space:pre-wrap;word-break:break-all}
#cliText:focus{outline:none;border-color:rgba(139,92,246,.7);box-shadow:0 0 0 3px rgba(124,58,237,.18)}
#cliLog{font-family:Consolas,monospace;font-size:12px;line-height:1.55;color:#A7F3D0;
background:var(--deep);border:1px solid var(--border);border-radius:11px;padding:12px 14px;
max-height:230px;overflow:auto;white-space:pre-wrap;margin:10px 0 0}
/* sticky progress */
#topbar{position:sticky;top:56px;z-index:55;background:rgba(14,19,28,.96);
border-bottom:1px solid var(--border);padding:7px 16px;display:flex;align-items:center;gap:14px;backdrop-filter:blur(8px)}
#topStatus{flex:1;min-width:0;font-size:13px;color:var(--muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#barWrap{flex:0 0 300px;height:8px;background:#1A2230;border-radius:99px;overflow:hidden}
#barFill{height:100%;width:0%;background:var(--gradBright);border-radius:99px;transition:width .3s;
box-shadow:0 0 12px rgba(34,211,238,.55)}
#barFill.indet{width:35%!important;animation:slide 1.1s infinite alternate ease-in-out}
#barFill.done{background:var(--emerald);box-shadow:0 0 12px rgba(52,211,153,.5)}
#barFill.error{background:var(--rose);box-shadow:0 0 12px rgba(251,113,133,.5)}
@keyframes slide{from{margin-left:0}to{margin-left:65%}}
#barMeta{font-family:Consolas,monospace;font-size:12px;color:var(--muted);white-space:nowrap;min-width:150px;text-align:right}
/* layout + nav rail */
#layout{display:flex;align-items:stretch;min-height:calc(100vh - 96px)}
#nav{width:224px;flex:0 0 224px;background:var(--panel);border-right:1px solid var(--border);
padding:14px 10px;display:flex;flex-direction:column;gap:6px;position:sticky;top:96px;
height:calc(100vh - 96px);overflow-y:auto}
.navbtn{display:flex;align-items:center;gap:11px;width:100%;text-align:left;background:transparent;
color:var(--muted);border:1px solid transparent;border-radius:12px;padding:9px 10px;cursor:pointer;margin:0;font:inherit}
.navbtn:hover{background:#1A2230;color:var(--text)}
.navIcon{width:34px;height:34px;flex:0 0 auto;border-radius:9px;background:#1A2230;color:#8FA3BC;
display:flex;align-items:center;justify-content:center;font-size:16px}
.navLabel{display:block;font-size:13px;font-weight:600;color:inherit;line-height:1.25}
.navSub{display:block;font-size:11px;color:#7C8DA6;line-height:1.3}
.navbtn.active{color:#fff}
.navbtn.active .navIcon{background:var(--gradBright);color:#fff;box-shadow:0 4px 14px rgba(6,182,212,.35)}
.navbtn.accent-cyan.active{background:rgba(6,182,212,.13);border-color:rgba(6,182,212,.5);box-shadow:0 0 18px rgba(6,182,212,.12)}
.navbtn.accent-violet.active{background:rgba(139,92,246,.14);border-color:rgba(139,92,246,.55);box-shadow:0 0 18px rgba(124,58,237,.16)}
.navbtn.accent-emerald.active{background:rgba(52,211,153,.12);border-color:rgba(52,211,153,.5);box-shadow:0 0 18px rgba(52,211,153,.12)}
.telemetry{margin-top:auto;background:var(--bg);border:1px solid var(--border);border-radius:12px;padding:12px}
.telemetry .tRow{display:flex;justify-content:space-between;font-size:11px;color:var(--muted);margin:3px 0}
.telemetry .tVal{font-family:Consolas,monospace;color:var(--cyan2)}
#telemetrySrc{font-family:Consolas,monospace;font-size:10.5px;color:#7C8DA6;word-break:break-all;margin-top:7px;line-height:1.5}
main{flex:1;min-width:0;padding:20px 22px 34px;max-width:1560px;margin:0 auto;width:100%}
/* workspace grid: preview + inspector */
#workGrid{display:grid;grid-template-columns:minmax(0,7fr) minmax(0,5fr);gap:20px;align-items:start}
#workGrid.full{grid-template-columns:minmax(0,1fr)}
section.page{display:none;min-width:0}
section.page.active{display:block}
.card{background:var(--panel);border:1px solid var(--border);border-radius:16px;padding:18px;
box-shadow:0 12px 32px rgba(0,0,0,.28)}
section.page>.card{padding:18px}
#page-ai>.card{border-color:rgba(139,92,246,.35)}
#page-queue>.card{border-color:rgba(52,211,153,.30)}
/* preview viewport */
#sourceCard{padding:0;overflow:hidden}
.viewHead{display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap;
padding:11px 16px;border-bottom:1px solid var(--border);background:var(--panel2)}
.viewTitle{font-size:13px;font-weight:700}
.stage{position:relative;aspect-ratio:16/9;background:var(--deep);display:flex;align-items:center;justify-content:center;overflow:hidden}
.stage video{width:100%;height:100%;object-fit:contain;background:#000}
#noSourceHint{position:absolute;inset:0;display:flex;flex-direction:column;gap:6px;align-items:center;
justify-content:center;text-align:center;padding:24px;color:var(--muted);font-size:13px;
background:radial-gradient(560px 260px at 50% 42%,rgba(6,182,212,.13),transparent 65%)}
#noSourceHint b{color:var(--text);font-size:15px}
.timelineWrap{padding:14px 16px 6px;background:var(--inset);border-top:1px solid var(--border)}
#timeline{position:relative;height:56px;background:var(--deep);border:1px solid var(--border);
border-radius:12px;cursor:pointer;overflow:hidden;user-select:none}
#waveBars{position:absolute;inset:0;display:flex;align-items:center;justify-content:space-between;padding:0 6px;opacity:.5}
.wbar{width:3px;border-radius:99px;background:rgba(34,211,238,.75)}
#inOutBracket{position:absolute;top:0;bottom:0;border-left:2px solid var(--amber);
border-right:2px solid var(--amber);background:rgba(251,191,36,.10);pointer-events:none}
#playhead{position:absolute;top:0;bottom:0;width:2px;background:var(--rose);
box-shadow:0 0 9px rgba(251,113,133,.8);pointer-events:none}
#playhead::before{content:"";position:absolute;top:0;left:-5px;border:6px solid transparent;border-top:7px solid var(--rose)}
.transport{display:flex;flex-wrap:wrap;align-items:center;gap:7px;padding:11px 16px 14px;background:var(--inset)}
.transport .spacer{flex:1}
.tbtn{background:#1A2230;color:var(--text);border:1px solid var(--border);border-radius:9px;
padding:7px 11px;font-size:12px;font-family:Consolas,monospace;cursor:pointer;margin:0}
.tbtn:hover{border-color:#3B4A63}
#playBtn{background:var(--cyan);color:#082F3A;border:0;width:38px;height:34px;font-size:14px;font-weight:700}
#playBtn:hover{background:var(--cyan2)}
#muteBtn.muted{color:var(--rose);border-color:rgba(251,113,133,.5)}
#timecode{font-family:Consolas,monospace;font-size:12px;background:var(--deep);
border:1px solid var(--border);border-radius:9px;padding:7px 11px}
.tbtn.inout{color:#FCD34D}.tbtn.inout:hover{border-color:rgba(251,191,36,.6)}
.tbtn.add{background:rgba(6,182,212,.16);border-color:rgba(6,182,212,.55);color:#A5F3FC;font-family:inherit;font-weight:700}
.srcRow{display:flex;gap:10px;align-items:center;flex-wrap:wrap;padding:12px 16px 4px}
.srcRow input{flex:1;min-width:210px}
#srcChips{padding:4px 16px 14px}
.chip{display:inline-block;background:var(--bg);border:1px solid var(--border);border-radius:99px;
padding:4px 11px;font-size:12px;margin:4px 4px 0 0;color:var(--muted)}
.chip b{color:var(--cyan2)}
/* forms + buttons */
label{display:block;color:var(--muted);font-size:12.5px;margin:12px 0 5px}
input,textarea,select{width:100%;background:var(--bg);color:var(--text);border:1px solid var(--border);
border-radius:9px;padding:9px 11px;font:inherit;font-size:13.5px}
input:focus,textarea:focus,select:focus{outline:none;border-color:rgba(6,182,212,.65);box-shadow:0 0 0 3px rgba(6,182,212,.15)}
input[type=range]{padding:0;accent-color:var(--cyan)}input[type=checkbox]{width:auto;accent-color:var(--cyan)}
.row{display:grid;grid-template-columns:1fr 1fr;gap:12px}
.row3{display:grid;grid-template-columns:1fr 1fr 1fr;gap:12px}
button{background:var(--grad);color:#fff;border:0;border-radius:10px;padding:11px 17px;
font-weight:700;font-size:13.5px;cursor:pointer;margin-top:16px;box-shadow:0 6px 18px rgba(109,40,217,.22)}
button:hover{filter:brightness(1.12)}
button.alt{background:var(--cyan);color:#082F3A;box-shadow:0 6px 16px rgba(6,182,212,.20)}
button.alt:hover{background:var(--cyan2)}
#page-ai button.alt{background:linear-gradient(120deg,#7C3AED,#06B6D4);color:#fff}
button.ghost{background:#1A2230;color:var(--text);border:1px solid var(--border);box-shadow:none}
button.small{padding:7px 12px;margin-top:0;font-size:12.5px}
button.danger:hover{background:rgba(251,113,133,.18);border-color:rgba(251,113,133,.5)}
fieldset{border:1px solid var(--border);border-radius:13px;margin:16px 0;padding:4px 15px 15px;background:rgba(14,19,28,.55)}
legend{color:var(--cyan2);font-weight:700;font-size:12.5px;padding:0 7px}
#page-ai legend{color:#C4B5FD}
.chk{display:flex;align-items:center;gap:8px;color:var(--text);font-size:13.5px;margin:10px 0 0}
.val{color:var(--cyan2);font-weight:700;font-family:Consolas,monospace}
.spike{display:grid;grid-template-columns:auto 1fr 90px 90px auto;gap:8px;align-items:center;margin:8px 0}
.spike input{padding:6px}.spikePreview{width:100%;max-height:320px;border-radius:10px;background:#000;margin:4px 0 14px}
/* filmstrip */
#filmstrip{display:flex;gap:9px;overflow-x:auto;padding:9px 2px}
#filmstrip figure{margin:0;flex:0 0 auto;text-align:center;cursor:pointer}
#filmstrip img{height:118px;aspect-ratio:9/16;object-fit:cover;border-radius:9px;border:2px solid transparent;display:block;background:var(--deep)}
#filmstrip figure:hover img{border-color:rgba(34,211,238,.7)}
#filmstrip figure.sel img{border-color:var(--cyan2);box-shadow:0 0 0 2px rgba(6,182,212,.35),0 6px 18px rgba(6,182,212,.25)}
#filmstrip figcaption{font-size:11px;color:var(--muted);margin-top:4px;font-family:Consolas,monospace}
/* deck + gallery cards */
#deckCard{margin-top:20px}
.deckHead{display:flex;align-items:center;gap:10px;flex-wrap:wrap}
#deckCount{background:rgba(6,182,212,.14);color:#A5F3FC;border:1px solid rgba(6,182,212,.4)}
#deckOut{display:grid;grid-template-columns:repeat(auto-fill,minmax(270px,1fr));gap:14px;margin-top:13px}
.deckCard{background:var(--bg);border:1px solid var(--border);border-radius:13px;padding:14px}
.deckCard:hover{border-color:rgba(6,182,212,.55)}
.badge{display:inline-block;padding:2px 8px;border-radius:6px;font-size:10px;font-weight:700;letter-spacing:.03em;margin-right:5px}
.badgeCyan{background:rgba(6,182,212,.85);color:#04222B}
.badgeGhost{background:#1A2230;color:var(--muted);border:1px solid var(--border)}
.deckName{font-weight:700;font-size:13px;margin:9px 0 3px;word-break:break-all}
.deckRange{font-family:Consolas,monospace;font-size:11.5px;color:var(--muted)}
.deckActs{display:flex;gap:7px;margin-top:12px;flex-wrap:wrap}
.clips{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:16px;margin-top:12px}
.clipbox{background:var(--bg);border:1px solid var(--border);border-radius:13px;padding:12px}
.clipbox:hover{border-color:#3B4A63}
.clipbox video{width:100%;border-radius:9px;background:#000}
.clipbox .files{font-size:13px;line-height:1.9;word-break:break-all}
.proj{border-top:1px solid var(--border);padding:16px 0}
/* queue table */
table.queue{width:100%;border-collapse:collapse;font-size:13.5px}
table.queue th{text-align:left;color:var(--muted);font-size:11px;text-transform:uppercase;
letter-spacing:.05em;padding:10px;border-bottom:1px solid var(--border);background:var(--panel2)}
table.queue td{padding:10px;border-bottom:1px solid #1C2536;vertical-align:middle}
table.queue tbody tr:hover{background:#171E2B}
.qstatus{display:inline-flex;align-items:center;gap:5px;padding:3px 10px;border-radius:99px;
font-size:11px;font-weight:700;border:1px solid var(--border);background:#1A2230;color:var(--muted)}
.q-rendering{color:#A5F3FC;border-color:rgba(6,182,212,.5);background:rgba(6,182,212,.13)}
.q-done{color:#6EE7B7;border-color:rgba(52,211,153,.45);background:rgba(52,211,153,.12)}
.q-error{color:#FDA4AF;border-color:rgba(251,113,133,.5);background:rgba(251,113,133,.12)}
.q-queued{color:var(--muted)}
.iconbtn{background:#1A2230;color:var(--text);border:1px solid var(--border);border-radius:8px;
padding:6px 10px;margin:0 2px;cursor:pointer;font-size:13px;box-shadow:none}
.iconbtn:hover{border-color:#3B4A63;filter:none}.iconbtn.danger:hover{background:rgba(251,113,133,.18)}
/* modal + toasts; #status is a hidden sink feeding the Logs sheet */
#status{display:none}
#modal{display:none;position:fixed;inset:0;background:rgba(3,5,9,.82);z-index:100;align-items:center;justify-content:center}
#modalBox{background:var(--panel);border:1px solid var(--border);border-radius:16px;padding:18px;
max-width:min(92vw,560px);width:100%;box-shadow:0 24px 60px rgba(0,0,0,.5)}
#modalBox video{width:100%;max-height:72vh;border-radius:10px;background:#000}
#toasts{position:fixed;bottom:16px;right:16px;z-index:120;display:flex;flex-direction:column;gap:9px;max-width:min(92vw,360px)}
.toast{display:flex;gap:11px;align-items:flex-start;background:var(--panel2);border:1px solid var(--border);
border-radius:13px;padding:12px 14px;box-shadow:0 16px 40px rgba(0,0,0,.45);animation:toastIn .25s ease}
.toast.out{opacity:0;transform:translateY(6px);transition:.35s}
@keyframes toastIn{from{opacity:0;transform:translateY(8px)}to{opacity:1}}
.toastIcon{width:22px;height:22px;flex:0 0 auto;border-radius:50%;display:flex;align-items:center;
justify-content:center;font-size:12px;font-weight:800;background:rgba(6,182,212,.16);color:var(--cyan2)}
.toast.success{border-color:rgba(52,211,153,.45)}.toast.success .toastIcon{background:rgba(52,211,153,.16);color:var(--emerald)}
.toast.error{border-color:rgba(251,113,133,.5)}.toast.error .toastIcon{background:rgba(251,113,133,.16);color:var(--rose)}
.toastTitle{font-size:13px;font-weight:700}.toastMsg{font-size:12px;color:var(--muted);margin-top:2px;word-break:break-word}
@media(max-width:1250px){#workGrid{grid-template-columns:minmax(0,1fr)}#activeFilePill{display:none}}
@media(max-width:900px){.row,.row3{grid-template-columns:1fr}
#layout{flex-direction:column}
#nav{width:auto;flex:none;position:static;height:auto;flex-direction:row;overflow-x:auto;border-right:0;border-bottom:1px solid var(--border)}
.navbtn{min-width:168px}.telemetry{display:none}
#barWrap{flex-basis:150px}#barMeta{min-width:0}.brandBy,.pillLocal{display:none}main{padding:16px 14px 30px}}
</style></head><body>
<header>
<div class=brandWrap>
<div class=logo><svg width=17 height=17 viewBox="0 0 24 24" fill=none stroke=#fff stroke-width=2><rect x=3 y=4 width=18 height=16 rx=2/><path d="M7 4v16M17 4v16M3 9h4M3 15h4M17 9h4M17 15h4"/></svg></div>
<div><div class=brandName>FFmpeg Studio <span class=local>Local</span></div>
<div class=brandBy>built by Devesh</div></div>
<span class="pill pillLocal"><span class=dot></span>Local • loopback-only</span>
</div>
<div class=headRight>
<div id=activeFilePill title="Active source">No source  •  --:--  •  —×—</div>
<input type=file id=file accept="video/*" style="display:none" onchange=upload()>
<button class=btnUpload onclick="document.getElementById('file').click()"><span aria-hidden=true>⬆</span> Upload Source Video</button>
<button id=cliToggle onclick=toggleCli() title="Show the live FFmpeg command"><span class=term>&gt;_</span> FFmpeg CLI</button>
<button id=logsToggle onclick=toggleLogs() title="Show status and job logs"><span aria-hidden=true>☰</span> Logs<span id=logBadge></span></button>
</div>
</header>

<div id=cliPanel style="display:none"><div class=cliInner>
<div class=cliHead>
<div class=cliTitle><span class=term style="font-family:Consolas,monospace">&gt;_</span> Live FFmpeg Pipeline Command
<span class=cliPrompt>devesh@studio:~/local-content-studio $</span>
<span class=pill id=cliEdited style="display:none">edited — live updates paused</span></div>
<div class=cliBtns>
<button class="ghost small" id=cliReset style="display:none" onclick=resetCli()>Reset to generated</button>
<button class="alt small" onclick=copyCli()>Copy Command</button>
<button class="small" onclick=runCli() title="Run this command with FFmpeg on this PC">▶ Run in FFmpeg</button>
<button class="ghost small" onclick="toggleCli(false)" title="Close">✕</button>
</div></div>
<textarea id=cliText rows=4 spellcheck=false oninput=markCliEdited()>Set a source video and manual range to see the exact FFmpeg command.</textarea>
<p class=hint style="margin:8px 0 0">Live-generated from the manual range + filters until you edit it. Running is safeguarded server-side: <b>ffmpeg only</b> (no shell), inputs from <span style="font-family:Consolas,monospace">input/</span>, outputs to <span style="font-family:Consolas,monospace">output/</span>. Text/caption overlay PNGs are generated by the studio during a normal render, so a raw CLI run may reference files that only exist then.</p>
<pre id=cliLog style="display:none"></pre>
</div></div>

<div id=logPanel style="display:none"><div class=cliInner>
<div class=cliHead>
<div class=logTitle><span aria-hidden=true>☰</span> Logs <span class=cliPrompt>status + job history, newest at the bottom</span></div>
<div class=cliBtns>
<button class="alt small" onclick=copyLogs()>Copy Logs</button>
<button class="ghost small" onclick=clearLogs()>Clear</button>
<button class="ghost small" onclick="toggleLogs(false)" title="Close">✕</button>
</div></div>
<div id=logBody aria-live=polite></div>
</div></div>
<div id=status>Ready.</div>

<div id=topbar><div id=topStatus>Ready.</div><div id=barWrap><div id=barFill></div></div><div id=barMeta></div></div>

<div id=layout>
<nav id=nav>
<button class="navbtn accent-cyan active" data-page=manual onclick="showPage('manual')"><span class=navIcon>✂</span><span><span class=navLabel>Manual Clipper</span><span class=navSub>Timeline &amp; Split</span></span></button>
<button class="navbtn accent-violet" data-page=ai onclick="showPage('ai')"><span class=navIcon>✦</span><span><span class=navLabel>AI Auto Clipper</span><span class=navSub>Highlights</span></span></button>
<button class="navbtn accent-cyan" data-page=filters onclick="showPage('filters')"><span class=navIcon>≣</span><span><span class=navLabel>Filters &amp; Audio</span><span class=navSub>-vf / -af Studio</span></span></button>
<button class="navbtn accent-violet" data-page=explainer onclick="showPage('explainer')"><span class=navIcon>▦</span><span><span class=navLabel>Faceless Explainer</span><span class=navSub>Script → scenes → voice</span></span></button>
<button class="navbtn accent-emerald" data-page=queue onclick="showPage('queue')"><span class=navIcon>▤</span><span><span class=navLabel>Render Queue</span><span class=navSub id=queueSub>Nothing queued yet</span></span></button>
<button class="navbtn accent-cyan" data-page=gallery onclick="showPage('gallery')"><span class=navIcon>▧</span><span><span class=navLabel>Gallery</span><span class=navSub>Rendered clips</span></span></button>
<div class=telemetry>
<div class=tRow><span>Server</span><span class=tVal>127.0.0.1:8765</span></div>
<div class=tRow><span>Mode</span><span class=tVal>loopback-only</span></div>
<div class=tRow><span>Cloud</span><span class=tVal>none</span></div>
<div id=telemetrySrc>no source loaded</div>
</div>
</nav>
<main>
<div id=workGrid>
<div class=card id=sourceCard>
<div class=viewHead><span class=viewTitle>Master Source Preview</span>
<button class="ghost small" onclick=useInputFrame() title="Capture the current frame as the vertical thumbnail">◉ Capture frame as thumbnail</button></div>
<div class=stage id=inputPreviewBox>
<video id=inputPreview controls preload="metadata"></video>
<div id=noSourceHint><b>No source video yet</b><span>Upload one above — Manual Clipper, AI Auto Clipper and Filters &amp; Audio share it.<br>Nothing leaves this PC.</span></div>
</div>
<div class=timelineWrap><div id=timeline onclick=seekTimeline(event) title="Click to seek">
<div id=waveBars></div><div id=inOutBracket style="display:none"></div><div id=playhead></div>
</div></div>
<div class=transport>
<button id=playBtn onclick=togglePlay() title="Play / pause">▶</button>
<button class=tbtn onclick="stepFrame(-1)" title="Previous frame">-1f</button>
<button class=tbtn onclick="stepFrame(1)" title="Next frame">+1f</button>
<button class=tbtn id=muteBtn onclick=toggleMute() title="Mute / unmute preview">🔊</button>
<span id=timecode>00:00:00.00 / 00:00:00.00</span>
<span class=spacer></span>
<button class="tbtn inout" id=setInBtn onclick=setIn()>Set In [ 0:00</button>
<button class="tbtn inout" id=setOutBtn onclick=setOut()>Set Out ] 0:30</button>
<button class="tbtn add" onclick=addToManual()>+ Add to manual</button>
</div>
<div class=srcRow><input id=filename placeholder="…or type a filename already in input/" onchange=showInputPreview()></div>
<div id=srcChips><span class=chip>No source video yet</span></div>
</div>
<section class="page active" id=page-manual><div class=card>
<h2>Manual Clipper</h2>
<p class=hint>Pick the range and formats, render. Look/sound edits live in <b>Filters &amp; Audio</b> and apply when you render from here.</p>
<div class=row><div><label>Start (mm:ss or seconds)</label><input id=mStart value="0:00"></div>
<div><label>End (mm:ss or seconds)</label><input id=mEnd value="0:30"></div></div>
<div class=row><div><label>Formats</label>
<label class=chk><input type=checkbox id=mFmt916 checked> 9:16 vertical (mobile)</label>
<label class=chk><input type=checkbox id=mFmt169> 16:9 landscape</label></div>
<div><label>Quality</label><select id=mQuality><option value=720>720p (fast)</option><option value=1080>1080p</option></select></div></div>
<p class=hint>Active filters: <span class=val id=fxSummary>none (defaults)</span>
<button class="ghost small" onclick="showPage('filters')">Open Filters &amp; Audio</button></p>
<fieldset><legend>Thumbnail filmstrip</legend>
<p class=hint style="margin:0">Click a frame to save it as the thumbnail (1080×1920, vertical). Included as thumbnail.jpg when you render a clip covering this moment.</p>
<div id=filmstrip><span class=hint>Upload a source video to sample frames…</span></div>
<div id=inputThumbOut class=hint style="margin-top:8px"></div></fieldset>
<fieldset><legend>Post text</legend>
<label>Your comment for the post</label><textarea id=mComment rows=2></textarea>
<div class=row><div><label>Credit (optional)</label><input id=mCredit></div>
<div><label>Hashtags</label><input id=mTags placeholder="gaming clips"></div></div>
</fieldset>
<button onclick=clip()>Render clip</button>
<button class=alt onclick="extractKind('extract-audio')">Extract audio only (MP3)</button>
<button class=alt onclick="extractKind('gif')">Export GIF</button>
<p class=hint>Output: clip + one posts.txt (X + YouTube + Instagram), added to the Render Queue. GIF is capped at 30 seconds.</p>
</div></section>
<section class="page" id=page-ai><div class=card>
<h2>AI Auto Clipper</h2>
<p class=hint>Finds loud moments in the shared source video. Preview each one, tick the good ones, render them all at once — they land in the Render Queue.</p>
<button class=alt onclick=spikes()>Find loud moments (audio spikes)</button>
<div id=spikeOut class=hint></div>
<button id=batchBtn onclick=batch() style="display:none">Render selected clips (batch)</button>
<div class=row><div><label>Formats</label>
<label class=chk><input type=checkbox id=aiFmt916 checked> 9:16 vertical (mobile)</label>
<label class=chk><input type=checkbox id=aiFmt169> 16:9 landscape</label></div>
<div><label>Quality</label><select id=aiQuality><option value=720>720p (fast)</option><option value=1080>1080p</option></select></div></div>
<label>Your comment for the posts</label><textarea id=aiComment rows=2></textarea>
<div class=row><div><label>Credit (optional)</label><input id=aiCredit></div>
<div><label>Hashtags</label><input id=aiTags placeholder="gaming clips"></div></div>
<p class=hint>Filters stay off in AI mode — use Manual Clipper + Filters &amp; Audio when you want edits. One posts.txt per clip plus posts-all.txt.</p>
</div></section>
<section class="page" id=page-filters><div class=card>
<h2>Filters &amp; Audio</h2>
<p class=hint>These settings apply to the selected clip when you render from <b>Manual Clipper</b> (and to MP3/GIF export). Everything is optional; defaults change nothing. The FFmpeg CLI preview at the top updates live as you change them.</p>

<fieldset><legend>Speed &amp; slow-motion</legend>
<div class=row><div><label>Speed</label><select id=fxSpeed>
<option value=0.25>0.25x slow-motion</option><option value=0.5>0.5x slow-motion</option>
<option value=0.75>0.75x</option><option value=1 selected>1x normal</option>
<option value=1.25>1.25x</option><option value=1.5>1.5x</option><option value=2>2x</option></select></div>
<div><label class=chk style="margin-top:34px"><input type=checkbox id=fxMinterp> Smooth slow-motion (frame interpolation — slow render)</label></div></div>
</fieldset>

<fieldset><legend>Audio</legend>
<label>Volume <span class=val id=fxVolumeVal>100%</span></label>
<input type=range id=fxVolume min=0 max=200 value=100 oninput="lab('fxVolume','fxVolumeVal','%')">
<div class=row>
<label class=chk><input type=checkbox id=fxMute> Mute</label>
<label class=chk><input type=checkbox id=fxNormalize> Loudness normalize</label></div>
<div class=row><div><label>Audio fade in (sec)</label><input id=fxAFadeIn type=number step=0.1 min=0 max=10 value=0></div>
<div><label>Audio fade out (sec)</label><input id=fxAFadeOut type=number step=0.1 min=0 max=10 value=0></div></div>
</fieldset>

<fieldset><legend>Video look</legend>
<div class=row><div><label>Video fade in (sec)</label><input id=fxVFadeIn type=number step=0.1 min=0 max=10 value=0></div>
<div><label>Video fade out (sec)</label><input id=fxVFadeOut type=number step=0.1 min=0 max=10 value=0></div></div>
<label>Brightness <span class=val id=fxBrightVal>0</span></label>
<input type=range id=fxBright min=-50 max=50 value=0 oninput="lab('fxBright','fxBrightVal','')">
<label>Contrast <span class=val id=fxContrastVal>100%</span></label>
<input type=range id=fxContrast min=50 max=150 value=100 oninput="lab('fxContrast','fxContrastVal','%')">
<label>Saturation <span class=val id=fxSatVal>100%</span></label>
<input type=range id=fxSat min=0 max=200 value=100 oninput="lab('fxSat','fxSatVal','%')">
<div class=row3>
<label class=chk><input type=checkbox id=fxFlip> Flip horizontal</label>
<label class=chk><input type=checkbox id=fxRotate> Rotate 90°</label>
<label class=chk><input type=checkbox id=fxReverse> Reverse (slow on long clips)</label></div>
</fieldset>

<fieldset><legend>Fill &amp; zoom punch-in</legend>
<div class=row><div><label>Vertical fill</label><select id=fxFill>
<option value=blur selected>Blurred background</option><option value=crop>Crop / fill frame</option></select></div>
<div><label>Crop/zoom <span class=val id=fxZoomVal>100%</span></label>
<input type=range id=fxZoom min=100 max=200 value=100 oninput="lab('fxZoom','fxZoomVal','%')"></div></div>
<div class=row3>
<div><label>Punch-in zoom (1.0 = off)</label><input id=fxPunchZoom type=number step=0.1 min=1 max=2 value=1></div>
<div><label>Punch start (sec into clip)</label><input id=fxPunchStart type=number step=0.1 min=0 value=0></div>
<div><label>Punch duration (sec)</label><input id=fxPunchDur type=number step=0.1 min=0.2 value=2></div></div>
<p class=hint>Punch-in smoothly zooms to the factor at the start time, holds, and eases back out.</p>
</fieldset>

<fieldset><legend>Text overlay (optional)</legend>
<label>Text (blank = none)</label><input id=fxText placeholder="e.g. WAIT FOR IT">
<div class=row><div><label>Position</label><select id=fxTextPos>
<option value=top>Top</option><option value=center>Center</option><option value=bottom selected>Bottom</option></select></div>
<div><label>Size</label><select id=fxTextSize><option>S</option><option selected>M</option><option>L</option></select></div></div>
</fieldset>

<fieldset><legend>Captions (manual, burned in)</legend>
<label>Caption lines — one per line: start-end text (seconds or mm:ss, relative to clip start)</label>
<textarea id=fxCaptions rows=4 placeholder="0-2 Wait for it...&#10;0:03-0:05 He actually did it"></textarea>
<label>Or upload an .srt file (times are from the source video start)</label>
<input type=file id=fxSrt accept=".srt" onchange=readSrt(this)>
<div id=srtOut class=hint></div>
<p class=hint>No auto-transcription — captions are exactly what you type or upload.</p>
</fieldset>

<button class=ghost onclick=resetEffects()>Reset filters</button>
<button onclick="showPage('manual')">Back to Manual Clipper to render</button>
</div></section>
<section class="page" id=page-explainer><div class=card>
<h2>Faceless Explainer</h2>
<h3>Plan with your local model (optional)</h3>
<p class=hint>Reusable without any cloud: your local model turns a topic into scenes below.
You review/edit before rendering. No model running? Edit the JSON manually — everything still works.</p>
<label>Preset</label><select id=preset onchange=preset()>
<option value=ollama>Ollama — 127.0.0.1:11434</option>
<option value=basalt>Basalt / llama.cpp server — 127.0.0.1:8081</option>
<option value=custom>Custom loopback endpoint</option></select>
<label>Endpoint (loopback only)</label><input id=endpoint value="http://127.0.0.1:11434/v1">
<label>Model name</label><input id=model value="qwen3:8b">
<label>Local-server API key (optional, stored only in config.json on this PC — never share it)</label>
<input id=apikey type=password placeholder="leave blank if none / unchanged">
<button class=alt onclick=saveCfg()>Save settings</button>
<button class=alt onclick=testLlm()>Test connection</button>
<label>Topic</label><input id=topic placeholder="How to build a PC">
<label>Audience</label><input id=audience value="complete beginners">
<button onclick=plan()>Generate scene plan (review below)</button>
<label>Title + scenes as JSON (heading, narration, flowchart nodes) — edit freely</label>
<textarea id=spec rows=24></textarea>
<label>Quality</label><select id=eq><option value=720>720p (fast)</option><option value=1080>1080p</option></select>
<button onclick=explainer()>Render explainer</button>
<p class=hint>Narration: calm tutorial style, Windows built-in voice on your PC. Captions are burned in. No camera needed.</p>
</div></section>
<section class="page" id=page-queue><div class=card>
<h2>Render Queue</h2>
<p class=hint>Clips queued and rendered from your source videos. Preview, download, or delete each one. Rows survive section switches; finished renders are re-read from the output folder.</p>
<button class=alt onclick=refreshQueue()>Refresh queue</button>
<div id=queueOut style="margin-top:12px">Loading…</div>
</div></section>
<section class="page" id=page-gallery><div class=card>
<h2>Gallery — your rendered clips</h2>
<p class=hint>Every project in the output folder, newest first. Preview plays right here; download one file or the whole project as one ZIP.</p>
<button class=alt onclick=loadGallery()>Refresh gallery</button>
<div id=galleryOut class=hint>Loading...</div></div></section>
</div>

<div class=card id=deckCard>
<div class=deckHead><h2 style="margin:0">Clip Deck</h2><span class=pill id=deckCount>0 clips</span></div>
<p class=hint style="margin:5px 0 0">Ranges staged from the timeline. Render one straight away, or load its range back into the inspector to tweak formats, filters and post text first.</p>
<div id=deckOut></div>
</div>

</main></div>

<div id=modal onclick="if(event.target===this)closeModal()"><div id=modalBox>
<h3 id=modalTitle style="margin:0 0 10px"></h3>
<video id=modalVideo controls autoplay></video>
<button class=ghost onclick=closeModal()>Close</button>
</div></div>
<div id=toasts aria-live=polite></div>

<script>
const $=id=>document.getElementById(id), st=$('status');
function showPage(name){document.querySelectorAll('section.page').forEach(s=>s.classList.toggle('active',s.id==='page-'+name));
 document.querySelectorAll('.navbtn').forEach(b=>b.classList.toggle('active',b.dataset.page===name));
 const insp=(name==='manual'||name==='ai'||name==='filters');
 $('sourceCard').style.display=insp?'':'none';
 $('workGrid').classList.toggle('full',!insp);
 $('deckCard').style.display=insp?'':'none';
 if(name==='gallery')loadGallery();if(name==='queue')renderQueue();window.scrollTo(0,0)}
function lab(id,out,suffix){$(out).textContent=$(id).value+suffix}
let _t0=null,_timer=null,_pct=null,_etaTxt='';
function fmtDur(s){s=Math.max(0,Math.round(s));const m=Math.floor(s/60),x=s%60;
 return m?m+'m '+String(x).padStart(2,'0')+'s':x+'s'}
function barMeta(){const parts=[];
 if(_pct!==null)parts.push(Math.round(_pct)+'%');
 if(_t0)parts.push('elapsed '+fmtDur((Date.now()-_t0)/1000));
 if(_etaTxt)parts.push(_etaTxt);
 $('barMeta').textContent=parts.join(' · ')}
function setBar(pct,state,eta){const w=$('barWrap'),f=$('barFill');
 if(state==='hide'){state='';pct=0}
 w.style.display='block';f.className=state==='indet'?'indet':state;
 _pct=(pct===null||pct===undefined)?null:Math.max(0,Math.min(100,pct));
 if(_pct!==null)f.style.width=_pct+'%';
 if(eta!==undefined)_etaTxt=eta;barMeta()}
function startTimer(){_t0=Date.now();clearInterval(_timer);
 _timer=setInterval(barMeta,500);barMeta()}
function stopTimer(){clearInterval(_timer);_timer=null;barMeta()}
/* ---------- log sheet: accumulate timestamped status/job entries ---------- */
let _logSeenLines=[],_logLastText='',_logErrCount=0;
function logNow(){const d=new Date();
 return [d.getHours(),d.getMinutes(),d.getSeconds()].map(x=>String(x).padStart(2,'0')).join(':')}
function appendLog(txt){txt=(txt||'').trim();if(!txt||txt===_logLastText)return;
 const lines=txt.split('\\n');let fresh;
 if(_logSeenLines.length&&lines.length>=_logSeenLines.length&&
    _logSeenLines.every((l,i)=>lines[i]===l))fresh=lines.slice(_logSeenLines.length);
 else fresh=lines;
 _logSeenLines=lines;_logLastText=txt;
 const links=[...st.querySelectorAll('a')];
 if(links.length)fresh=fresh.filter(l=>l.trim()&&!links.some(a=>a.textContent===l.trim()));
 if(!fresh.length&&!links.length)return;
 const body=$('logBody');if(!body)return;
 const entry=document.createElement('div');
 const isErr=/ERROR|failed|Not connected/i.test(fresh.join('\\n'));
 entry.className='logEntry'+(isErr?' err':'');
 const time=document.createElement('span');time.className='logTime';time.textContent='['+logNow()+']';
 entry.appendChild(time);
 entry.appendChild(document.createTextNode(fresh.join('\\n')));
 links.forEach(a=>{entry.appendChild(document.createElement('br'));
  const c=a.cloneNode(true);entry.appendChild(c)});
 body.appendChild(entry);
 while(body.children.length>500)body.firstChild.remove();
 if($('logPanel').style.display!=='none')body.scrollTop=body.scrollHeight;
 else if(isErr){_logErrCount++;const b=$('logBadge');
  b.textContent=_logErrCount;b.style.display='inline-block'}}
function toggleLogs(force){const d=$('logPanel');
 const open=force!==undefined?force:d.style.display==='none';
 if(open){$('cliPanel').style.display='none';$('cliToggle').classList.remove('open')}
 d.style.display=open?'':'none';
 $('logsToggle').classList.toggle('open',open);
 if(open){_logErrCount=0;const b=$('logBadge');b.textContent='';b.style.display='none';
  const body=$('logBody');body.scrollTop=body.scrollHeight}}
function clearLogs(){$('logBody').innerHTML='';_logSeenLines=[];_logLastText='';
 _logErrCount=0;const b=$('logBadge');b.textContent='';b.style.display='none'}
async function copyLogs(){const txt=$('logBody').innerText;
 try{await navigator.clipboard.writeText(txt);toast('Logs copied','Log sheet copied to clipboard','success')}
 catch(e){const ta=document.createElement('textarea');ta.value=txt;document.body.appendChild(ta);
  ta.select();document.execCommand('copy');ta.remove();
  toast('Logs copied','Log sheet copied to clipboard','success')}}
appendLog('Ready.');
new MutationObserver(()=>{const txt=st.textContent;appendLog(txt);
 $('topStatus').textContent=txt.split('\\n').slice(-3).join('\\n');
 if(/^(ERROR|.*failed|Not connected)/i.test(txt.trim())){setBar(100,'error','');stopTimer()}
 else if(/^(Uploaded:|Done:|Batch done|Found \\d|Plan ready|Connected:|Saved |Thumbnail|Effects reset|Filters reset)/.test(txt.trim()))
  {if(!_timer)setBar(100,'done','')}
}).observe(st,{childList:true,characterData:true,subtree:true});
$('spec').value=JSON.stringify(SAMPLE,null,2);
fetch('/api/llm/config').then(r=>r.json()).then(d=>{$('endpoint').value=d.endpoint;$('model').value=d.model}).catch(()=>{});
async function j(url,opt){const r=await fetch(url,opt);const d=await r.json();if(!r.ok)throw new Error(d.error||r.status);return d}
function esc(s){return String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]))}
function encPath(p){return p.split('/').map(encodeURIComponent).join('/')}
function fmt(s){s=Math.max(0,Math.round(s));const h=Math.floor(s/3600),m=Math.floor(s%3600/60),x=s%60;
 return (h?h+':'+String(m).padStart(2,'0'):m)+':'+String(x).padStart(2,'0')}
function parseT(v){const p=String(v).trim().split(':');
 if(p.length>3||p.some(x=>x===''||isNaN(+x)||+x<0)||p.slice(1).some(x=>+x>=60))return NaN;
 return p.reduce((a,x)=>a*60+ +x,0)}
function fmtSize(b){if(!b&&b!==0)return'—';if(b<1024)return b+' B';
 if(b<1048576)return (b/1024).toFixed(0)+' KB';return (b/1048576).toFixed(1)+' MB'}

/* ---------- source upload / probe / filmstrip ---------- */
async function upload(){const f=$('file').files[0];if(!f)return;
 st.textContent='Uploading '+f.name+' ...';startTimer();setBar(0,'','ETA estimating…');
 try{const d=await new Promise((res,rej)=>{const x=new XMLHttpRequest();
  x.open('POST','/api/upload?filename='+encodeURIComponent(f.name));
  x.upload.onprogress=e=>{if(!e.lengthComputable)return;
   const pct=e.loaded/e.total*100,el=(Date.now()-_t0)/1000;
   const rate=el>0?e.loaded/el:0,eta=rate>0?(e.total-e.loaded)/rate:null;
   setBar(pct,'',(e.loaded/1048576).toFixed(1)+' / '+(e.total/1048576).toFixed(1)+' MB'+
    (eta!==null&&pct<100?' · ETA ~'+fmtDur(eta):''))};
  x.onload=()=>{try{const d=JSON.parse(x.responseText);
   x.status<300?res(d):rej(new Error(d.error||x.status))}catch(e){rej(e)}};
  x.onerror=()=>rej(new Error('network error'));x.send(f)});
 $('filename').value=d.filename;showInputPreview();stopTimer();setBar(100,'done','');
 st.textContent='Uploaded: '+d.filename+' ('+(d.bytes/1048576).toFixed(1)+' MB)';toast('Source loaded',d.filename,'success')}
 catch(e){stopTimer();setBar(100,'error','');st.textContent='Upload failed: '+e.message}}
function showInputPreview(){const n=$('filename').value.trim();if(!n)return;
 $('inputPreview').src='/input/'+encodeURIComponent(n);
 $('inputPreviewBox').style.display='';$('noSourceHint').style.display='none';
 probeSource(n);loadFilmstrip(n);scheduleCli()}
async function probeSource(n){try{const d=await j('/api/probe',{method:'POST',
 headers:{'Content-Type':'application/json'},body:JSON.stringify({filename:n})});
 const chips=[`<span class=chip><b>${esc(d.filename)}</b></span>`];
 if(d.width&&d.height)chips.push(`<span class=chip>${d.width}×${d.height}</span>`);
 if(d.duration)chips.push(`<span class=chip>${fmt(d.duration)}</span>`);
 if(d.fps)chips.push(`<span class=chip>${d.fps} fps</span>`);
 if(d.size)chips.push(`<span class=chip>${fmtSize(d.size)}</span>`);
 chips.push(`<span class=chip>${d.has_audio?'audio ✓':'no audio'}</span>`);
 $('srcChips').innerHTML=chips.join('');updateActiveFile(d)}
 catch(e){$('srcChips').innerHTML=`<span class=chip>${esc(n)}</span><span class=chip>probe failed: ${esc(e.message)}</span>`;updateActiveFile({filename:n})}}
async function loadFilmstrip(n){$('filmstrip').innerHTML='<span class=hint>Sampling frames…</span>';
 try{const d=await j('/api/filmstrip',{method:'POST',
  headers:{'Content-Type':'application/json'},body:JSON.stringify({filename:n})});
 $('filmstrip').innerHTML=d.frames.map(fr=>
  `<figure data-t="${fr.time}" onclick="selectFrame(${fr.time},this)" title="Save frame at ${fmt(fr.time)} as thumbnail">`+
  `<img src="${fr.url}" loading=lazy><figcaption>${fmt(fr.time)}</figcaption></figure>`).join('')}
 catch(e){$('filmstrip').innerHTML='<span class=hint>Filmstrip failed: '+esc(e.message)+'</span>'}}
async function selectFrame(t,el){document.querySelectorAll('#filmstrip figure')
  .forEach(f=>f.classList.toggle('sel',f===el));
 $('inputPreview').currentTime=t;window._thumbTime=t;
 try{const d=await j('/api/thumbnail',{method:'POST',headers:{'Content-Type':'application/json'},
 body:JSON.stringify({filename:$('filename').value,time:t})});
 $('inputThumbOut').innerHTML='Thumbnail saved at '+fmt(t)+' — '+
  `<a href="/input/${encodeURIComponent(d.file)}?download=1">${esc(d.file)}</a>`+
  `<br><img src="/input/${encodeURIComponent(d.file)}?t=${Date.now()}" style="width:180px;border-radius:8px;margin-top:6px">`+
  '<br>Included as thumbnail.jpg when you render a clip covering this moment.';
 st.textContent='Thumbnail frame saved: '+d.file;toast('Thumbnail saved',d.file+' at '+fmt(t),'success')}
 catch(e){st.textContent='Thumbnail failed: '+e.message}}
function setStartFromPreview(){$('mStart').value=fmt($('inputPreview').currentTime||0);
 st.textContent='Manual start set to '+$('mStart').value;scheduleCli()}
async function useInputFrame(){selectFrame($('inputPreview').currentTime||0,null)}

/* ---------- formats / effects / CLI preview ---------- */
function getFormats(prefix){const f=[];if($(prefix+'Fmt916').checked)f.push('9x16');
 if($(prefix+'Fmt169').checked)f.push('16x9');return f}
function getEffects(){return{speed:+$('fxSpeed').value,minterpolate:$('fxMinterp').checked,
 volume:+$('fxVolume').value,mute:$('fxMute').checked,normalize:$('fxNormalize').checked,
 audio_fade_in:+$('fxAFadeIn').value,audio_fade_out:+$('fxAFadeOut').value,
 video_fade_in:+$('fxVFadeIn').value,video_fade_out:+$('fxVFadeOut').value,
 brightness:+$('fxBright').value,contrast:+$('fxContrast').value,saturation:+$('fxSat').value,
 flip:$('fxFlip').checked,rotate90:$('fxRotate').checked,reverse:$('fxReverse').checked,
 fill:$('fxFill').value,zoom:+$('fxZoom').value,
 punch_zoom:+$('fxPunchZoom').value,punch_start:+$('fxPunchStart').value,punch_duration:+$('fxPunchDur').value,
 text:$('fxText').value,text_position:$('fxTextPos').value,text_size:$('fxTextSize').value,
 captions:$('fxCaptions').value,captions_srt:window._srtText||''}}
function fxSummaryText(){const e=getEffects(),parts=[];
 if(e.speed!==1)parts.push(e.speed+'x speed');
 if(e.mute)parts.push('muted');else if(e.volume!==100)parts.push('volume '+e.volume+'%');
 if(e.normalize)parts.push('normalize');
 if(e.audio_fade_in||e.audio_fade_out)parts.push('audio fades');
 if(e.video_fade_in||e.video_fade_out)parts.push('video fades');
 if(e.brightness)parts.push('brightness '+e.brightness);
 if(e.contrast!==100)parts.push('contrast '+e.contrast+'%');
 if(e.saturation!==100)parts.push('saturation '+e.saturation+'%');
 if(e.flip)parts.push('flip');if(e.rotate90)parts.push('rotate 90°');
 if(e.reverse)parts.push('reverse');
 if(e.fill==='crop')parts.push('crop fill');
 if(e.zoom!==100)parts.push('zoom '+e.zoom+'%');
 if(e.punch_zoom>1)parts.push('punch-in '+e.punch_zoom+'x');
 if(e.text)parts.push('text overlay');
 if(e.captions.trim()||e.captions_srt)parts.push('captions');
 return parts.length?parts.join(', '):'none (defaults)'}
function resetEffects(){$('fxSpeed').value='1';$('fxMinterp').checked=false;
 $('fxVolume').value=100;$('fxMute').checked=false;$('fxNormalize').checked=false;
 ['fxAFadeIn','fxAFadeOut','fxVFadeIn','fxVFadeOut'].forEach(i=>$(i).value=0);
 $('fxBright').value=0;$('fxContrast').value=100;$('fxSat').value=100;
 ['fxFlip','fxRotate','fxReverse'].forEach(i=>$(i).checked=false);
 $('fxFill').value='blur';$('fxZoom').value=100;
 $('fxPunchZoom').value=1;$('fxPunchStart').value=0;$('fxPunchDur').value=2;
 $('fxText').value='';$('fxCaptions').value='';window._srtText='';$('fxSrt').value='';
 $('srtOut').textContent='';
 [['fxVolume','fxVolumeVal','%'],['fxBright','fxBrightVal',''],['fxContrast','fxContrastVal','%'],
  ['fxSat','fxSatVal','%'],['fxZoom','fxZoomVal','%']].forEach(a=>lab(a[0],a[1],a[2]));
 st.textContent='Filters reset to defaults (no change).';scheduleCli()}
function readSrt(inp){const f=inp.files[0];if(!f)return;
 f.text().then(t=>{window._srtText=t;
  $('srtOut').textContent='Loaded '+f.name+' ('+t.length+' chars) — will burn in on render.';
  scheduleCli()})}
let _cliTimer=null;
function scheduleCli(){$('fxSummary').textContent=fxSummaryText();
 clearTimeout(_cliTimer);_cliTimer=setTimeout(updateCli,350)}
async function updateCli(){if(window._cliEdited)return;const r={start:parseT($('mStart').value),end:parseT($('mEnd').value)};
 if(isNaN(r.start)||isNaN(r.end)||r.end-r.start<0.5){
  $('cliText').value='Fix the manual start/end (mm:ss, end after start) to preview the command.';return}
 const formats=getFormats('m');
 if(!formats.length){$('cliText').value='Tick at least one format (9:16 and/or 16:9).';return}
 try{const d=await j('/api/cli-preview',{method:'POST',
  headers:{'Content-Type':'application/json'},
  body:JSON.stringify({filename:$('filename').value.trim(),start:r.start,end:r.end,
   quality:$('mQuality').value,formats,effects:getEffects()})});
 $('cliText').value=d.commands.join('\\n\\n')}
 catch(e){$('cliText').value='CLI preview unavailable: '+e.message}}
async function copyCli(){const t=$('cliText');t.select();
 try{await navigator.clipboard.writeText(t.value);
  st.textContent='FFmpeg command copied.';toast('Command copied','FFmpeg CLI copied to clipboard','success')}
 catch(e){document.execCommand('copy');
  st.textContent='FFmpeg command selected/copied.';toast('Command copied','FFmpeg CLI copied to clipboard','success')}}
document.addEventListener('input',e=>{
 if(e.target.closest('#page-manual,#page-filters'))scheduleCli();
 if(e.target.closest('#page-filters'))applyLiveFilter();
 if(e.target.id==='mStart'||e.target.id==='mEnd')updateTimeline()});
document.addEventListener('change',e=>{
 if(e.target.closest('#page-manual,#page-filters'))scheduleCli();
 if(e.target.closest('#page-filters'))applyLiveFilter()});

/* ---------- render queue ---------- */
let QUEUE=[],_qid=0;
function addQueueRows(rows){const ids=rows.map(r=>{r.id=++_qid;r.session=true;
 return r.id});QUEUE=[...rows,...QUEUE];renderQueue();return ids}
function setQueueStatus(ids,idx,status,pct){ids.forEach((id,i)=>{
 const row=QUEUE.find(r=>r.id===id);if(!row)return;
 if(status==='batch'){row.status=i<idx-1?'done':i===idx-1?'rendering':'queued';
  row.pct=i===idx-1?pct:null}
 else{row.status=status;row.pct=pct}});renderQueue()}
function renderQueue(){const out=$('queueOut');updateQueueSub();if(!out)return;
 if(!QUEUE.length){out.innerHTML='<p class=hint>Queue is empty — render a clip or batch and it will appear here.</p>';return}
 const rows=QUEUE.map((r,i)=>{
  const statusTxt=r.status+(r.status==='rendering'&&r.pct!==null&&r.pct!==undefined
   ?' '+Math.round(r.pct)+'%':'');
  const acts=[];
  if(r.preview)acts.push(`<button class=iconbtn title="Preview" onclick="previewClip('${r.preview}','${esc(r.name).replace(/'/g,"")}')">▶</button>`);
  if(r.download)acts.push(`<a href="${r.download}"><button class=iconbtn title="Download clip">⬇</button></a>`);
  if(r.zip)acts.push(`<a href="${r.zip}"><button class=iconbtn title="Download project ZIP">ZIP</button></a>`);
  if(r.project)acts.push(`<button class="iconbtn danger" title="Delete clip" onclick="deleteClip('${esc(r.project)}','${esc(r.clip||'.')}',${r.id})">🗑</button>`);
  return `<tr><td>${i+1}</td><td><b>${esc(r.name)}</b></td><td>${esc(r.range||'—')}</td>`+
   `<td>${esc((r.formats||[]).join(' + ')||'—')}</td>`+
   `<td><span class="qstatus q-${r.status}">${esc(statusTxt)}</span></td>`+
   `<td>${r.size?fmtSize(r.size):'—'}</td><td>${acts.join('')}</td></tr>`}).join('');
 out.innerHTML='<table class=queue><thead><tr><th>#</th><th>Name</th><th>Range</th>'+
  '<th>Format</th><th>Status</th><th>Size</th><th>Actions</th></tr></thead><tbody>'+
  rows+'</tbody></table>'}
async function refreshQueue(){try{const d=await j('/api/gallery');
 const done=[];
 d.projects.forEach(pr=>pr.clips.forEach(c=>{
  const vid=c.files.find(f=>f.endsWith('clip-9x16.mp4')||f.endsWith('explainer-9x16.mp4'))
            ||c.files.find(f=>f.endsWith('.mp4'))
            ||c.files.find(f=>f.endsWith('.mp3')||f.endsWith('.gif'));
  const size=c.files.filter(f=>/\\.(mp4|mp3|gif)$/.test(f))
    .reduce((a,f)=>a+((c.sizes||{})[f]||0),0);
  done.push({id:++_qid,name:c.title,project:pr.project,clip:c.folder,
   range:(c.start!==null&&c.start!==undefined&&c.end!==null&&c.end!==undefined)
    ?fmt(c.start)+'–'+fmt(c.end):'—',
   formats:c.formats&&c.formats.length?c.formats:
    (vid&&vid.endsWith('.mp3')?['MP3']:vid&&vid.endsWith('.gif')?['GIF']:[]),
   status:'done',size:size||null,
   preview:vid?'/files/'+encPath(pr.project+'/'+vid):null,
   download:vid?'/files/'+encPath(pr.project+'/'+vid)+'?download=1':null,
   zip:'/api/zip/'+encodeURIComponent(pr.project)})}));
 const live=QUEUE.filter(r=>r.session&&r.status!=='done');
 QUEUE=[...live,...done];renderQueue()}
 catch(e){$('queueOut').textContent='Queue failed: '+e.message}}
async function deleteClip(project,clip,id){
 if(!confirm('Delete this clip from the output folder?\\n\\n'+project+
   (clip&&clip!=='.'?' / '+clip:'')+'\\n\\nThis cannot be undone.'))return;
 try{await j('/api/delete-clip',{method:'POST',
  headers:{'Content-Type':'application/json'},
  body:JSON.stringify({project,clip})});
 QUEUE=QUEUE.filter(r=>r.id!==id);renderQueue();loadGallery();
 st.textContent='Deleted: '+project+(clip&&clip!=='.'?'/'+clip:'');toast('Clip deleted',project,'info')}
 catch(e){st.textContent='Delete failed: '+e.message}}
function previewClip(url,title){$('modalTitle').textContent=title;
 $('modalVideo').src=url;$('modal').style.display='flex'}
function closeModal(){const v=$('modalVideo');v.pause();v.removeAttribute('src');
 v.load();$('modal').style.display='none'}

/* ---------- manual / AI renders ---------- */
function manualRange(){const start=parseT($('mStart').value),end=parseT($('mEnd').value);
 if(isNaN(start)||isNaN(end)||end-start<0.5){alert('Use mm:ss (like 1:30) or seconds (like 90), with end after start.');return null}
 return{start,end}}
function srcBase(){return ($('filename').value.trim()||'source').replace(/\\.[^.]+$/,'')}
async function clip(){const r=manualRange();if(!r)return;
 const formats=getFormats('m');
 if(!formats.length)return alert('Tick at least one format (9:16 and/or 16:9).');
 startTimer();setBar(null,'indet','estimating…');window._batchTotal=0;
 const qids=addQueueRows([{name:srcBase()+' ('+fmt(r.start)+'–'+fmt(r.end)+')',
  range:fmt(r.start)+'–'+fmt(r.end),formats,status:'rendering',pct:null}]);
 try{const d=await j('/api/clip',{method:'POST',headers:{'Content-Type':'application/json'},
 body:JSON.stringify({filename:$('filename').value,start:r.start,end:r.end,
 comment:$('mComment').value,credit:$('mCredit').value,hashtags:$('mTags').value,
 quality:$('mQuality').value,formats,effects:getEffects(),
 thumb_time:window._thumbTime})});poll(d.job,qids)}
 catch(e){setQueueStatus(qids,0,'error');stopTimer();setBar(100,'error','');
  st.textContent='Render failed: '+e.message}}
async function extractKind(kind){const r=manualRange();if(!r)return;
 startTimer();setBar(null,'indet','estimating…');window._batchTotal=0;
 st.textContent=(kind==='gif'?'Exporting GIF...':'Extracting audio...');
 const qids=addQueueRows([{name:srcBase()+' ('+fmt(r.start)+'–'+fmt(r.end)+')',
  range:fmt(r.start)+'–'+fmt(r.end),formats:[kind==='gif'?'GIF':'MP3'],
  status:'rendering',pct:null}]);
 try{const d=await j('/api/'+kind,{method:'POST',headers:{'Content-Type':'application/json'},
 body:JSON.stringify({filename:$('filename').value,start:r.start,end:r.end,
 effects:getEffects()})});poll(d.job,qids)}
 catch(e){setQueueStatus(qids,0,'error');stopTimer();setBar(100,'error','');
  st.textContent='Export failed: '+e.message}}
async function spikes(){st.textContent='Scanning audio...';startTimer();setBar(null,'indet','estimating…');
 try{const d=await j('/api/spikes',{method:'POST',headers:{'Content-Type':'application/json'},
 body:JSON.stringify({filename:$('filename').value})});
 const srcFile=encodeURIComponent($('filename').value.trim());
 $('spikeOut').innerHTML=d.spikes.map((s,i)=>
  `<div class=spike><input type=checkbox class=spikeCheck checked>`+
  `<span>Loud at ${fmt(s.time)} (${s.level_db} dB)</span>`+
  `<input class=spikeStart value="${fmt(s.suggested_start)}" title="Start mm:ss" onchange=updateSpikePreview(this)>`+
  `<input class=spikeEnd value="${fmt(s.suggested_end)}" title="End mm:ss" onchange=updateSpikePreview(this)>`+
  `<a href="#" onclick="useSpikeManual(${s.suggested_start},${s.suggested_end});return false">edit manually</a></div>`+
  `<video class=spikePreview controls preload="metadata" style="width:100%;max-height:320px;border-radius:8px;background:#000;margin:4px 0 14px" src="/input/${srcFile}#t=${s.suggested_start},${s.suggested_end}"></video>`).join('')
  ||'No spikes found.';
 $('batchBtn').style.display=d.spikes.length?'':'none';
 stopTimer();setBar(100,'done','');st.textContent='Found '+d.spikes.length+' loud moments. Tick the ones you want, adjust start/end, then Render selected clips (batch).'}
 catch(e){stopTimer();setBar(100,'error','');st.textContent='Spike scan failed: '+e.message}}
function useSpikeManual(a,b){$('mStart').value=fmt(a);$('mEnd').value=fmt(b);showPage('manual');
 st.textContent='Manual range set to '+fmt(a)+' – '+fmt(b)+'. Add filters, then Render clip.';scheduleCli()}
async function batch(){const rows=[...document.querySelectorAll('.spike')];
 const clips=rows.filter(r=>r.querySelector('.spikeCheck').checked).map(r=>({
  start:parseT(r.querySelector('.spikeStart').value),
  end:parseT(r.querySelector('.spikeEnd').value)}));
 if(!clips.length)return alert('Tick at least one clip first.');
 if(clips.some(c=>isNaN(c.start)||isNaN(c.end)||c.end-c.start<1))
  return alert('Each clip needs mm:ss start/end with end after start.');
 const formats=getFormats('ai');
 if(!formats.length)return alert('Tick at least one format (9:16 and/or 16:9).');
 st.textContent='Rendering '+clips.length+' clips...';startTimer();setBar(0,'','ETA estimating… (after first clip)');window._batchTotal=clips.length;window._clipStart=Date.now();window._clipTimes=[];
 const qids=addQueueRows(clips.map((c,i)=>({
  name:srcBase()+' clip '+(i+1)+' ('+fmt(c.start)+'–'+fmt(c.end)+')',
  range:fmt(c.start)+'–'+fmt(c.end),formats,
  status:i===0?'rendering':'queued',pct:null})));
 try{const d=await j('/api/batch',{method:'POST',headers:{'Content-Type':'application/json'},
 body:JSON.stringify({filename:$('filename').value,clips,
 comment:$('aiComment').value,credit:$('aiCredit').value,
 hashtags:$('aiTags').value,quality:$('aiQuality').value,formats,thumb_time:window._thumbTime})});poll(d.job,qids)}
 catch(e){setQueueStatus(qids,0,'error');stopTimer();setBar(100,'error','');
  st.textContent='Batch failed: '+e.message}}
function updateSpikePreview(inp){const row=inp.closest('.spike');
 const vid=row.nextElementSibling;if(!vid||vid.tagName!=='VIDEO')return;
 const a=parseT(row.querySelector('.spikeStart').value),
       b=parseT(row.querySelector('.spikeEnd').value);
 if(isNaN(a)||isNaN(b)||b<=a)return;
 const base=vid.src.split('#')[0];vid.src=base+'#t='+a+','+b;vid.load()}
async function poll(id,qids){let lastClip=0;for(;;){const d=await j('/api/job/'+id);
 st.textContent=d.log.join('\\n');
 const m=d.log.join('\\n').match(/Clip (\\d+) of (\\d+)/g);
 if(m&&window._batchTotal){const cur=+m[m.length-1].match(/Clip (\\d+)/)[1],tot=window._batchTotal;
  if(cur>lastClip){if(lastClip>=1)window._clipTimes.push((Date.now()-window._clipStart)/1000);
   window._clipStart=Date.now();lastClip=cur}
  const doneClips=cur-1,pct=doneClips/tot*100;
  const avg=window._clipTimes.length?window._clipTimes.reduce((a,b)=>a+b,0)/window._clipTimes.length:null;
  setBar(pct,'',avg?'ETA ~'+fmtDur(avg*(tot-doneClips))+' (estimate)':'ETA estimating… (after first clip)');
  if(qids)setQueueStatus(qids,cur,'batch',pct)}
 if(d.status==='done'){stopTimer();setBar(100,'done','');
  if(qids){QUEUE=QUEUE.filter(r=>!qids.includes(r.id))}
  st.innerHTML=d.log.join('\\n')+'\\n\\n'+
  `<a href="/api/zip/${encodeURIComponent(d.folder)}">Download all (ZIP)</a>\\n`+
  d.files.map(f=>`<a href="/files/${encPath(d.folder+'/'+f)}" target=_blank>${f}</a>`).join('\\n');
  loadGallery();refreshQueue();toast('Render complete','Output in '+(d.folder||'output/'),'success');return}
 if(d.status==='error'){stopTimer();setBar(100,'error','');
  if(qids)setQueueStatus(qids,0,'error');
  st.textContent='ERROR: '+d.error;toast('Render failed',d.error,'error');return}
 await new Promise(r=>setTimeout(r,1200))}}

/* ---------- gallery / explainer ---------- */
async function useClipFrame(btn,project,clip){const box=btn.closest('.clipbox');
 const v=box.querySelector('video');const when=v?v.currentTime||0:0;
 try{const d=await j('/api/thumbnail',{method:'POST',headers:{'Content-Type':'application/json'},
 body:JSON.stringify({project,clip,time:when})});
 st.textContent='Thumbnail saved at '+fmt(when)+': '+d.file+' (included in ZIP)';
 loadGallery()}
 catch(e){st.textContent='Thumbnail failed: '+e.message}}
async function loadGallery(){try{const d=await j('/api/gallery');
 if(!d.projects.length){$('galleryOut').innerHTML='Nothing rendered yet. Render a clip or batch first.';return}
 $('galleryOut').innerHTML=d.projects.map(pr=>{
  const clips=pr.clips.map(c=>{
   const vid=c.files.find(f=>f.endsWith('clip-9x16.mp4')||f.endsWith('explainer-9x16.mp4'))
             ||c.files.find(f=>f.endsWith('.mp4'));
   const links=c.files.map(f=>
    `<a href="/files/${encPath(pr.project+'/'+f)}?download=1">${esc(f.split('/').pop())}</a>`).join(' · ');
   return `<div class=clipbox>`+(vid?
    `<video controls preload="metadata" src="/files/${encPath(pr.project+'/'+vid)}"></video>`:'')+
    `<div><b>${esc(c.title)}</b></div>`+
    (vid?`<button class=alt onclick="useClipFrame(this,'${esc(pr.project)}','${esc(c.folder)}')">Use this frame as thumbnail</button>`:'')+
    `<div class=files>${links}</div></div>`}).join('');
  const pfiles=pr.project_files.map(f=>
   `<a href="/files/${encPath(pr.project+'/'+f)}?download=1">${esc(f)}</a>`).join(' · ');
  return `<div class=proj><h3>${esc(pr.project)}</h3>`+
   `<a href="/api/zip/${encodeURIComponent(pr.project)}"><button>Download all (ZIP)</button></a>`+
   (pfiles?`<div class=files style="margin-top:8px">${pfiles}</div>`:'')+
   `<div class=clips>${clips}</div></div>`}).join('')}
 catch(e){$('galleryOut').textContent='Gallery failed: '+e.message}}
function preset(){const p=$('preset').value;
 if(p==='ollama'){$('endpoint').value='http://127.0.0.1:11434/v1';$('model').value='qwen3:8b'}
 if(p==='basalt'){$('endpoint').value='http://127.0.0.1:8081/v1';$('model').value='Qwen3.8-Flash-Next'}}
async function saveCfg(){const d=await j('/api/llm/config',{method:'POST',
 headers:{'Content-Type':'application/json'},body:JSON.stringify({endpoint:$('endpoint').value,
 model:$('model').value,api_key:$('apikey').value})});$('apikey').value='';
 st.textContent='Saved local model settings: '+d.endpoint+' · '+d.model+(d.has_key?' · key stored locally':'')}
async function testLlm(){st.textContent='Testing local model connection...';
 try{const d=await j('/api/llm/test',{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'});
 st.textContent='Connected: '+d.endpoint+'\\nModel: '+d.model+' (listed: '+d.model_listed+')\\nAvailable: '+(d.available_models.join(', ')||'none reported')}
 catch(e){st.textContent='Not connected: '+e.message}}
async function plan(){await saveCfg();startTimer();setBar(null,'indet','estimating…');st.textContent='Asking your local model for a scene plan (can take a minute)...';
 try{const d=await j('/api/llm/plan',{method:'POST',headers:{'Content-Type':'application/json'},
 body:JSON.stringify({topic:$('topic').value,audience:$('audience').value})});
 $('spec').value=JSON.stringify(d.spec,null,2);
 stopTimer();setBar(100,'done','');st.textContent='Plan ready below. Review/edit the scenes, then Render explainer.'}
 catch(e){stopTimer();setBar(100,'error','');st.textContent='Planner failed: '+e.message+'\\nManual editing below still works.'}}
async function explainer(){let spec;try{spec=JSON.parse($('spec').value)}catch(e){return alert('JSON error: '+e)}
 startTimer();setBar(null,'indet','estimating…');window._batchTotal=0;
 const qids=addQueueRows([{name:(spec.title||'Explainer'),range:'—',
  formats:['9x16','16x9'],status:'rendering',pct:null}]);
 try{const d=await j('/api/explainer',{method:'POST',headers:{'Content-Type':'application/json'},
 body:JSON.stringify({spec,quality:$('eq').value})});poll(d.job,qids)}
 catch(e){setQueueStatus(qids,0,'error');stopTimer();setBar(100,'error','');
  st.textContent='Explainer failed: '+e.message}}
loadGallery();refreshQueue();scheduleCli();
/* ---------- v0.5 shell: toasts / CLI drawer / transport / timeline / deck ---------- */
function toast(title,msg,type){const box=$('toasts');if(!box)return;
 const el=document.createElement('div');el.className='toast '+(type||'info');
 el.innerHTML='<div class=toastIcon>'+(type==='success'?'✓':type==='error'?'!':'◉')+'</div>'+
  '<div><div class=toastTitle></div><div class=toastMsg></div></div>';
 el.querySelector('.toastTitle').textContent=title;
 el.querySelector('.toastMsg').textContent=msg||'';
 box.appendChild(el);while(box.children.length>4)box.firstChild.remove();
 setTimeout(()=>{el.classList.add('out');setTimeout(()=>el.remove(),350)},4200)}
function updateQueueSub(){const el=$('queueSub');if(!el)return;
 const done=QUEUE.filter(r=>r.status==='done').length;
 el.textContent=QUEUE.length?done+'/'+QUEUE.length+' exported':'Nothing queued yet'}
function updateActiveFile(d){window._srcDur=d.duration||window._srcDur||0;
 window._srcFps=d.fps||window._srcFps||30;
 const parts=[d.filename||'No source'];
 parts.push(d.duration?fmt(d.duration):'--:--');
 parts.push(d.width&&d.height?d.width+'×'+d.height:'—×—');
 $('activeFilePill').textContent=parts.join('  •  ');
 $('telemetrySrc').textContent=(d.filename||'no source')+
  (d.width?' · '+d.width+'×'+d.height:'')+(d.duration?' · '+fmt(d.duration):'');
 updateTimeline()}
function toggleCli(force){const d=$('cliPanel');
 const open=force!==undefined?force:d.style.display==='none';
 if(open){$('logPanel').style.display='none';$('logsToggle').classList.remove('open')}
 d.style.display=open?'':'none';
 $('cliToggle').classList.toggle('open',open);
 if(open&&!window._cliEdited)updateCli()}
function markCliEdited(){window._cliEdited=true;
 $('cliEdited').style.display='';$('cliReset').style.display=''}
function resetCli(){window._cliEdited=false;
 $('cliEdited').style.display='none';$('cliReset').style.display='none';
 updateCli();toast('CLI reset','Back to the generated command','info')}
async function runCli(){const cmd=$('cliText').value.trim();
 if(!cmd)return toast('Nothing to run','Generate or type an FFmpeg command first','error');
 if(!confirm('Run this command in FFmpeg on this PC?\\n\\n'+cmd+
  '\\n\\nSafeguards: the server runs ffmpeg only (no shell), reads inputs from input/ and writes outputs to output/. Review the command before confirming.'))return;
 const log=$('cliLog');log.style.display='';log.textContent='Starting FFmpeg…';
 startTimer();setBar(null,'indet','running FFmpeg CLI…');window._batchTotal=0;
 const qids=addQueueRows([{name:'FFmpeg CLI run',range:'—',formats:['CLI'],
  status:'rendering',pct:null}]);
 try{const d=await j('/api/cli-run',{method:'POST',
  headers:{'Content-Type':'application/json'},body:JSON.stringify({command:cmd})});
  const id=d.job||d.id;if(!id)throw new Error('server returned no job id');
  pollCli(id,qids)}
 catch(e){setQueueStatus(qids,0,'error');stopTimer();setBar(100,'error','');
  log.textContent='ERROR: '+e.message;st.textContent='CLI run failed: '+e.message;
  toast('CLI run failed',e.message,'error')}}
async function pollCli(id,qids){for(;;){const d=await j('/api/job/'+id);
 const lines=(d.log||[]).join('\\n');
 $('cliLog').textContent=lines;$('cliLog').scrollTop=$('cliLog').scrollHeight;
 st.textContent=lines;
 if(d.status==='done'){stopTimer();setBar(100,'done','');
  if(qids)QUEUE=QUEUE.filter(r=>!qids.includes(r.id));
  let extra='';
  if(d.folder)extra+='\\n\\nDownload all (ZIP): /api/zip/'+encodeURIComponent(d.folder);
  if(d.files&&d.files.length)extra+='\\n'+d.files.join('\\n');
  $('cliLog').textContent=lines+extra;
  st.innerHTML=esc(lines)+(d.folder?
   '\\n\\n<a href="/api/zip/'+encodeURIComponent(d.folder)+'">Download all (ZIP)</a>':'')+
   (d.files||[]).map(f=>'\\n<a href="/files/'+encPath(d.folder+'/'+f)+'" target=_blank>'+esc(f)+'</a>').join('');
  loadGallery();refreshQueue();
  toast('FFmpeg run complete','Output in '+(d.folder||'output/'),'success');return}
 if(d.status==='error'){stopTimer();setBar(100,'error','');
  if(qids)setQueueStatus(qids,0,'error');
  $('cliLog').textContent=lines+'\\nERROR: '+d.error;
  st.textContent='ERROR: '+d.error;toast('FFmpeg run failed',d.error,'error');return}
 await new Promise(r=>setTimeout(r,900))}}
/* transport + waveform timeline (playhead / in-out bracket are real) */
function fmtTC(s){s=Math.max(0,s||0);const h=Math.floor(s/3600),
 m=Math.floor(s%3600/60),x=Math.floor(s%60),cs=Math.floor((s%1)*100);
 return String(h).padStart(2,'0')+':'+String(m).padStart(2,'0')+':'+
  String(x).padStart(2,'0')+'.'+String(cs).padStart(2,'0')}
function srcDur(){const v=$('inputPreview');
 return (v&&isFinite(v.duration)&&v.duration>0)?v.duration:(window._srcDur||0)}
function buildWaveform(){const w=$('waveBars');if(!w||w.children.length)return;
 for(let i=0;i<72;i++){const b=document.createElement('div');b.className='wbar';
  const h=18+Math.abs(Math.sin(i*0.45)*62+Math.cos(i*1.2)*16);
  b.style.height=Math.min(92,h)+'%';w.appendChild(b)}}
function updateTimeline(){const v=$('inputPreview'),dur=srcDur(),cur=v?v.currentTime||0:0;
 const pct=t=>dur?Math.max(0,Math.min(100,t/dur*100)):0;
 $('playhead').style.left=pct(cur)+'%';
 const a=parseT($('mStart').value),b=parseT($('mEnd').value);
 const br=$('inOutBracket');
 if(!isNaN(a)&&!isNaN(b)&&dur){br.style.display='';
  br.style.left=pct(Math.min(a,b))+'%';
  br.style.width=Math.max(0,pct(Math.max(a,b))-pct(Math.min(a,b)))+'%'}
 else br.style.display='none';
 $('timecode').textContent=fmtTC(cur)+' / '+fmtTC(dur);
 $('setInBtn').textContent='Set In [ '+(isNaN(a)?'--:--':fmt(a));
 $('setOutBtn').textContent='Set Out ] '+(isNaN(b)?'--:--':fmt(b));
 $('playBtn').innerHTML=(v&&!v.paused)?'❚❚':'▶'}
function seekTimeline(e){const dur=srcDur();
 if(!dur)return toast('No source yet','Upload a source video first','info');
 const r=$('timeline').getBoundingClientRect();
 const ratio=Math.max(0,Math.min(1,(e.clientX-r.left)/r.width));
 $('inputPreview').currentTime=ratio*dur;updateTimeline()}
function togglePlay(){const v=$('inputPreview');
 if(!srcDur())return toast('No source yet','Upload a source video first','info');
 v.paused?v.play():v.pause();updateTimeline()}
function stepFrame(dir){const v=$('inputPreview');
 v.pause();v.currentTime=Math.max(0,(v.currentTime||0)+dir/(window._srcFps||30));
 updateTimeline()}
function toggleMute(){window._userMute=!window._userMute;applyLiveFilter();
 $('muteBtn').classList.toggle('muted',!!window._userMute)}
function setIn(){setStartFromPreview();updateTimeline()}
function setOut(){$('mEnd').value=fmt($('inputPreview').currentTime||0);
 st.textContent='Manual end set to '+$('mEnd').value;scheduleCli();updateTimeline()}
/* clip deck (manual ranges staged for render) */
let DECK=[];
function addToManual(){const r=manualRange();if(!r)return;
 DECK.unshift({start:r.start,end:r.end,formats:getFormats('m'),
  name:srcBase()+' ('+fmt(r.start)+'–'+fmt(r.end)+')'});
 renderDeck();showPage('manual');
 toast('Clip added to deck',fmt(r.start)+' – '+fmt(r.end),'success')}
function renderDeck(){$('deckCount').textContent=DECK.length+' clip'+(DECK.length===1?'':'s');
 $('deckOut').innerHTML=DECK.length?DECK.map((c,i)=>
  '<div class=deckCard><div class=deckBadges><span class="badge badgeCyan">✂ MANUAL</span>'+
  c.formats.map(f=>'<span class="badge badgeGhost">'+esc(f)+'</span>').join('')+'</div>'+
  '<div class=deckName>'+esc(c.name)+'</div>'+
  '<div class=deckRange>'+fmt(c.start)+' → '+fmt(c.end)+' · '+(c.end-c.start).toFixed(1)+'s</div>'+
  '<div class=deckActs><button class="alt small" onclick="deckRender('+i+')">Render</button>'+
  '<button class="ghost small" onclick="deckLoad('+i+')">Load range</button>'+
  '<button class="ghost small danger" onclick="DECK.splice('+i+',1);renderDeck()">Remove</button></div></div>').join('')
 :'<p class=hint>No staged clips yet — set In/Out on the timeline and press “+ Add to manual”, or render straight from the inspector.</p>'}
function deckLoad(i){const c=DECK[i];$('mStart').value=fmt(c.start);
 $('mEnd').value=fmt(c.end);showPage('manual');scheduleCli();updateTimeline();
 const v=$('inputPreview');if(srcDur())v.currentTime=c.start}
function deckRender(i){deckLoad(i);clip()}
/* live look preview on the source video */
function applyLiveFilter(){const v=$('inputPreview');if(!v)return;
 const b=1+(+$('fxBright').value)/100,c=(+$('fxContrast').value)/100,
  s=(+$('fxSat').value)/100;
 v.style.filter='brightness('+b+') contrast('+c+') saturate('+s+')';
 v.style.transform=$('fxFlip').checked?'scaleX(-1)':'';
 try{v.playbackRate=+$('fxSpeed').value}catch(e){}
 v.muted=!!window._userMute||$('fxMute').checked}
(function initShell(){buildWaveform();renderDeck();applyLiveFilter();
 const v=$('inputPreview');
 ['timeupdate','loadedmetadata','play','pause','seeked'].forEach(ev=>
  v.addEventListener(ev,updateTimeline));
 setInterval(updateTimeline,500);updateTimeline();updateQueueSub();
 setBar(0,'','')})();

</script></body></html>""".replace("SAMPLE", json.dumps(SAMPLE))
