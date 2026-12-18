/* ULA Network Engine — discrete offline educational network model.
   All packets are in-memory records; no socket, hardware or external network access. */
(function(root,factory){const api=factory();if(typeof module==="object"&&module.exports)module.exports=api;else root.ULAEngine=api})(typeof globalThis!=="undefined"?globalThis:this,function(){
"use strict";
const transit=new Set(["switch","hub","ap","firewall"]);
function ipNum(s){if(typeof s!=="string"||!/^\d{1,3}(\.\d{1,3}){3}$/.test(s)||s.split(".").some(x=>+x>255))return null;return s.split(".").reduce((a,x)=>(a*256+Number(x))>>>0,0)}
function ipText(n){return [n>>>24,(n>>>16)&255,(n>>>8)&255,n&255].join(".")}
function maskNum(s){const m=ipNum(s||"255.255.255.0");if(m===null)return null;const inv=(~m)>>>0;return (inv&(inv+1))===0?m:null}
function sameSubnet(a,b,mask){const x=ipNum(a),y=ipNum(b),m=maskNum(mask);return x!==null&&y!==null&&m!==null&&((x&m)>>>0)===((y&m)>>>0)}
function address(n){return n?.ip||""}function mask(n){return n?.deviceMask||"255.255.255.0"}
function vlan(n){return Math.max(1,Math.min(4094,Number(n?.vlan)||1))}
function getNode(net,id){return net.nodes.find(n=>n.id===id||n.name.toLowerCase()===String(id).toLowerCase()||n.ip===id||n.secondaryIP===id)||null}
function port(l,n){return l[0]===n.id?l[2]:l[3]}
function admits(net,l,n,v){if(n.type==="switch"){const assigned=Number(n.portVlans?.[port(l,n)]||0);if(assigned&&assigned!==v)return false}return true}
function bfs(net,start,end,opts={}){
 if(!start||!end)return null;if(start===end)return [start];
 const v=opts.vlan||1,ns=new Map(net.nodes.map(n=>[n.id,n])),q=[[start]],seen=new Set([start]);
 while(q.length){const path=q.shift(),a=path.at(-1),an=ns.get(a);for(const l of net.links){let b=l[0]===a?l[1]:l[1]===a?l[0]:null;if(!b||seen.has(b)||l[5]===false)continue;const bn=ns.get(b);if(!bn||bn.up===false||an?.up===false||!admits(net,l,an,v)||!admits(net,l,bn,v))continue;if(b===end)return [...path,b];if(!transit.has(bn.type)&&!(opts.routing&&bn.type==="router"))continue;seen.add(b);q.push([...path,b])}}
 return null;
}
function route(net,src,dst){
 if(!src||!dst)return {ok:false,error:"Manba yoki manzil topilmadi"};
 if(src.up===false||dst.up===false)return {ok:false,error:"Interfeys o‘chirilgan"};
 if(src.id===dst.id)return {ok:true,path:[src.id],routed:false};
 const s=address(src),d=address(dst);if(ipNum(s)===null||ipNum(d)===null)return {ok:false,error:"IPv4 manzil sozlanmagan"};
 if(net.nodes.filter(n=>n.ip===d).length>1||net.nodes.filter(n=>n.ip===s).length>1)return {ok:false,error:"Takrorlangan IPv4 manzil"};
 if(sameSubnet(s,d,mask(src))&&sameSubnet(s,d,mask(dst))){
  if(vlan(src)!==vlan(dst)&&src.type!=="router"&&dst.type!=="router")return {ok:false,error:"Bir subnetdagi qurilmalar VLAN orqali ajratilgan"};
  const p=bfs(net,src.id,dst.id,{vlan:vlan(src)});return p?{ok:true,path:p,routed:false}:{ok:false,error:"L2 ulanish yoki VLAN mos emas"};
 }
 if(src.type==="router"){const out=bfs(net,src.id,dst.id,{vlan:vlan(dst)});if(out&&(sameSubnet(src.secondaryIP,d,src.secondaryMask||mask(src))||sameSubnet(s,d,mask(src))))return {ok:true,path:out,routed:true};return {ok:false,error:"Routerda mos chiqish tarmog‘i yo‘q"}}
 const gw=net.nodes.find(n=>n.type==="router"&&(n.ip===src.gateway||n.secondaryIP===src.gateway));
 if(!gw)return {ok:false,error:"Default gateway topilmadi"};if(!sameSubnet(s,src.gateway,mask(src)))return {ok:false,error:"Gateway boshqa subnetda"};
 const first=bfs(net,src.id,gw.id,{vlan:vlan(src)});if(!first)return {ok:false,error:"Gateway orqali L2 yo‘l yo‘q"};
 const directly=sameSubnet(gw.ip,d,mask(gw))||sameSubnet(gw.secondaryIP,d,gw.secondaryMask||mask(gw));
 if(!directly)return {ok:false,error:"Routerda maqsad subnet interfeysi yo‘q"};
 const back=dst.type==="router"||dst.gateway===gw.ip||dst.gateway===gw.secondaryIP;
 if(!back)return {ok:false,error:"Qaytish gateway sozlanmagan"};
 const second=bfs(net,gw.id,dst.id,{vlan:vlan(dst)});
 if(!second)return {ok:false,error:"Maqsad tarmoqqa L2 yo‘l yo‘q"};
 return {ok:true,path:[...first,...second.slice(1)],routed:true};
}
function eventsFor(net,path,proto,detail,reverse=false){let p=reverse?[...path].reverse():path;const rows=[];for(let i=0;i<p.length-1;i++){const a=getNode(net,p[i]),b=getNode(net,p[i+1]);rows.push({proto,src:a.name,dst:b.name,srcId:a.id,dstId:b.id,status:"O‘tdi",detail,bytes:proto==="ICMP"?64:proto==="ARP"?42:proto==="DHCP"?342:96,srcIP:a.ip||"—",dstIP:b.ip||"—"})}return rows}
function fail(src,dst,proto,error){return {ok:false,error,events:[{proto,src:src?.name||"—",dst:dst?.name||"—",srcId:src?.id,dstId:dst?.id,status:"Xatolik",detail:error,bytes:0,srcIP:src?.ip||"—",dstIP:dst?.ip||"—"}]}}
function ping(net,source,target){
 const a=getNode(net,source),b=getNode(net,target),r=route(net,a,b);if(!r.ok)return fail(a,b,"ICMP",r.error);
 return {ok:true,path:r.path,events:[...eventsFor(net,r.path,"ARP","Next-hop MAC so‘rovi"),...eventsFor(net,r.path,"ARP","ARP javobi",true),...eventsFor(net,r.path,"ICMP","Echo Request"),...eventsFor(net,r.path,"ICMP","Echo Reply",true)],hops:r.path.length-1};
}
function dhcp(net,source){
 const a=getNode(net,source);if(!a)return fail(null,null,"DHCP","Qurilma topilmadi");
 for(const b of net.nodes.filter(n=>n.type==="server"&&n.dhcpEnabled!==false&&ipNum(n.ip)!==null)){
  if(vlan(a)!==vlan(b))continue;const p=bfs(net,a.id,b.id,{vlan:vlan(a)});if(!p)continue;const m=maskNum(mask(b));if(m===null)continue;const base=(ipNum(b.ip)&m)>>>0,broadcast=(base|~m)>>>0;let start=Math.max(base+1,ipNum(b.poolStart)||base+100),last=Math.min(broadcast-1,ipNum(b.poolEnd)||base+200);let chosen=null;
  const used=new Set(net.nodes.filter(n=>n.id!==a.id).map(n=>n.ip));for(let i=start;i<=last&&i-start<4096;i++){if(!used.has(ipText(i))){chosen=ipText(i);break}}
  if(!chosen)return fail(a,b,"DHCP","DHCP poolda bo‘sh IP yo‘q");
  const gw=net.nodes.find(n=>n.type==="router"&&sameSubnet(n.ip,b.ip,mask(b))&&bfs(net,a.id,n.id,{vlan:vlan(a)}));a.ip=chosen;a.deviceMask=mask(b);a.gateway=gw?.ip||"";a.dns=b.ip;
  return {ok:true,ip:chosen,events:[...eventsFor(net,p,"DHCP","Discover"),...eventsFor(net,p,"DHCP","Offer: "+chosen,true),...eventsFor(net,p,"DHCP","Request"),...eventsFor(net,p,"DHCP","ACK: "+chosen,true)]};
 }return fail(a,null,"DHCP","LAN ichida DHCP server topilmadi");
}
function dns(net,source,name){
 const a=getNode(net,source),b=getNode(net,a?.dns)||net.nodes.find(n=>n.type==="server"&&n.dnsEnabled!==false);let r=route(net,a,b);if(!r.ok||b?.type!=="server"||b.dnsEnabled===false)return fail(a,b,"DNS",r.ok?"DNS xizmati o‘chirilgan":r.error);
 const records={...Object.fromEntries(net.nodes.filter(n=>ipNum(n.ip)!==null).map(n=>[n.name.toLowerCase()+".lan",n.ip])), "ula.local":b.ip,...b.dnsRecords};const ip=records[String(name).toLowerCase()];if(!ip)return fail(a,b,"DNS","DNS yozuvi topilmadi: "+name);
 return {ok:true,ip,events:[...eventsFor(net,r.path,"DNS","A? "+name),...eventsFor(net,r.path,"DNS","A "+ip,true)]};
}
function exchange(net,source,target,proto){proto=String(proto).toUpperCase();if(proto==="ICMP")return ping(net,source,target);if(proto==="DHCP")return dhcp(net,source);if(proto==="DNS")return dns(net,source,target);let a=getNode(net,source),b=getNode(net,target),r=route(net,a,b);if(!r.ok)return fail(a,b,proto,r.error);if(proto==="HTTP"&&(b.type!=="server"||b.httpEnabled===false))return fail(a,b,"HTTP","HTTP server faol emas");
 let events=[];if(proto==="HTTP"||proto==="TCP")events=[...eventsFor(net,r.path,"TCP","SYN"),...eventsFor(net,r.path,"TCP","SYN-ACK",true),...eventsFor(net,r.path,"TCP","ACK")];if(proto==="HTTP")events.push(...eventsFor(net,r.path,"HTTP","GET /"),...eventsFor(net,r.path,"HTTP","200 OK",true));else if(proto==="UDP")events.push(...eventsFor(net,r.path,"UDP","Datagram uzatildi"));else if(!["TCP","HTTP"].includes(proto))return fail(a,b,proto,"Protokol qo‘llab-quvvatlanmaydi");return {ok:true,path:r.path,events}}
return {ipNum,ipText,maskNum,sameSubnet,getNode,bfs,route,ping,dhcp,dns,exchange,vlan};
});
