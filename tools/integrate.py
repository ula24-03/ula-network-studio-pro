from pathlib import Path
p=Path("ULA-Network-Studio-Android/app/src/main/assets/index.html")
s=p.read_text()
# Preserve visual components, replace mocked event loop, protocol and configuration content.
s=s.replace("<script>\nconst I=",'<script src="engine.js"></script>\n<script>\nconst I=')
for name in ['save','loadTemplate','renderGraph','go','renderMain','deviceScreen','pcScreen','selectedDevice','ports','ifaceTable','cliScreen','command','inspector','events','settings','exportProject','stepPacket','togglePlay','resetSimulation','clearEvents','pingDemo','eventStep']:
    s=s.replace('function '+name+'(', 'function old_'+name+'(',1)
# Original go/render use dynamically resolved names, allowing original polished UI to stay in place.
s=s.replace('iconBtn("packet","go(\\\'inspector\\\')","Paket inspektori")','iconBtn("packet","openTraffic()","Paket yuborish")',1)
s=s.replace('state.mode==="Simulation"&&state.packetStep%Math.max(1,state.links.length)===i','state.mode==="Simulation"&&state.activeEdge&&((state.activeEdge[0]===l[0]&&state.activeEdge[1]===l[1])||(state.activeEdge[1]===l[0]&&state.activeEdge[0]===l[1]))')
s=s.replace('let x=(a.x+b.x)/2,y=(a.y+b.y)/2;','let x=(a.x+b.x)/2,y=(a.y+b.y)/2;')
s=s.replace('window.ULA={go,state,render,icon:ic,devices:devTypes};render();','/* ENGINE_INTEGRATION */')
# More accessible/compact traffic form in modal.
s=s.replace('</style>', '''
.trafficform{padding:8px 4px 15px}.trafficform .field{margin-bottom:12px}.trafficform .field select{width:100%}.trafficform .field input{width:100%}.packet-action{display:flex;gap:8px;margin-top:10px;flex-wrap:wrap}.packet-action .btn{flex:1}.traffic-summary{line-height:1.55;font-size:12px;color:var(--muted);padding:12px}.event-error{color:#fca5a5;background:#452332}.menu .json-box{width:100%;height:230px;background:#071421;border:1px solid #385069;color:#cee8fb;padding:10px;border-radius:8px;font:11px var(--mono)}.simline strong{font-size:10px}.simline .iconbtn{min-width:34px}.port{min-height:24px}.btn:active{transform:translateY(1px)}.screen .section-title{margin-top:14px}.detail-note{font-size:11px;color:var(--muted);line-height:1.55;word-break:break-word}
@media (orientation:landscape) and (min-width:600px){.menu{max-height:96dvh}}
</style>''')
p.write_text(s)
