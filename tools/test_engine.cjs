const assert=require("node:assert/strict");
const E=require("../app/src/main/assets/engine.js");
let count=0;function test(n,f){f();console.log("PASS",n);count++}
function net(){return {nodes:[
{id:"r",name:"Router0",type:"router",ip:"192.168.1.1",deviceMask:"255.255.255.0",vlan:1,up:true},
{id:"s",name:"Switch0",type:"switch",ip:"192.168.1.254",portVlans:{},vlan:1},
{id:"p",name:"PC-01",type:"pc",ip:"192.168.1.10",gateway:"192.168.1.1",dns:"192.168.1.2",vlan:1},
{id:"q",name:"PC-02",type:"pc",ip:"192.168.1.11",gateway:"192.168.1.1",dns:"192.168.1.2",vlan:1},
{id:"v",name:"Server0",type:"server",ip:"192.168.1.2",dhcpEnabled:true,httpEnabled:true,dnsEnabled:true,deviceMask:"255.255.255.0",vlan:1}
],links:[["r","s","Fa0/0","Fa0/1"],["s","p","Fa0/2","Eth0"],["s","q","Fa0/3","Eth0"],["s","v","Fa0/4","Eth0"]]}}
test("IPv4 strict parse",()=>{assert.equal(E.ipNum("192.168.1.10"),3232235786);assert.equal(E.ipNum("300.1.1.1"),null);assert.equal(E.ipText(3232235786),"192.168.1.10")});
test("mask contiguous",()=>{assert.equal(E.maskNum("255.255.255.0"),4294967040);assert.equal(E.maskNum("255.0.255.0"),null)});
test("subnet /24 and /26",()=>{assert.equal(E.sameSubnet("10.0.0.10","10.0.0.62","255.255.255.192"),true);assert.equal(E.sameSubnet("10.0.0.10","10.0.0.65","255.255.255.192"),false)});
test("LAN ICMP actual path",()=>{const r=E.ping(net(),"p","q");assert.equal(r.ok,true);assert.deepEqual(r.path,["p","s","q"]);assert.equal(r.events.length,8)});
test("ARP request reply",()=>{const r=E.ping(net(),"p","r");assert.equal(r.events.filter(x=>x.proto==="ARP").length,4)});
test("cable removed",()=>{let n=net();n.links.pop();assert.equal(E.ping(n,"p","v").ok,false)});
test("interface shutdown",()=>{let n=net();E.getNode(n,"q").up=false;assert.equal(E.ping(n,"p","q").ok,false)});
test("invalid IP",()=>{let n=net();E.getNode(n,"p").ip="—";assert.equal(E.ping(n,"p","q").ok,false)});
test("duplicate IPv4",()=>{let n=net();E.getNode(n,"p").ip=E.getNode(n,"q").ip;assert.equal(E.ping(n,"p","q").ok,false)});
test("VLAN mismatch",()=>{let n=net();E.getNode(n,"q").vlan=20;assert.equal(E.ping(n,"p","q").ok,false)});
test("VLAN switch port mismatch",()=>{let n=net();E.getNode(n,"s").portVlans={"Fa0/2":10,"Fa0/3":20};E.getNode(n,"p").vlan=10;E.getNode(n,"q").vlan=10;assert.equal(E.ping(n,"p","q").ok,false)});
test("VLAN same access",()=>{let n=net();E.getNode(n,"s").portVlans={"Fa0/2":10,"Fa0/3":10};E.getNode(n,"p").vlan=10;E.getNode(n,"q").vlan=10;assert.equal(E.ping(n,"p","q").ok,true)});
test("two subnet gateway routing",()=>{let n=net();E.getNode(n,"q").ip="192.168.2.10";E.getNode(n,"q").gateway="192.168.2.1";E.getNode(n,"r").secondaryIP="192.168.2.1";const r=E.ping(n,"p","q");assert.equal(r.ok,true);assert.ok(r.path.includes("r"))});
test("missing gateway",()=>{let n=net();E.getNode(n,"p").gateway="";E.getNode(n,"q").ip="192.168.2.10";assert.equal(E.ping(n,"p","q").ok,false)});
test("DHCP DORA",()=>{let n=net();E.getNode(n,"p").ip="—";const r=E.dhcp(n,"p");assert.equal(r.ok,true);assert.equal(E.getNode(n,"p").ip,"192.168.1.100");assert.ok(r.events.some(x=>x.detail.startsWith("ACK")))});
test("DHCP unique pool",()=>{let n=net();E.dhcp(n,"p");const r=E.dhcp(n,"q");assert.equal(r.ip,"192.168.1.101")});
test("DHCP disabled",()=>{let n=net();E.getNode(n,"v").dhcpEnabled=false;assert.equal(E.dhcp(n,"p").ok,false)});
test("DNS success",()=>{let r=E.dns(net(),"p","ula.local");assert.equal(r.ip,"192.168.1.2");assert.equal(r.events.length,4)});
test("DNS unknown",()=>{assert.equal(E.dns(net(),"p","nonexistent.lan").ok,false)});
test("HTTP response",()=>{let r=E.exchange(net(),"p","v","HTTP");assert.equal(r.ok,true);assert.ok(r.events.some(x=>x.detail==="200 OK"))});
test("HTTP no server",()=>{assert.equal(E.exchange(net(),"p","q","HTTP").ok,false)});
test("TCP handshake",()=>{let r=E.exchange(net(),"p","v","TCP");assert.deepEqual([...new Set(r.events.map(x=>x.detail))],["SYN","SYN-ACK","ACK"])});
test("UDP path",()=>{let r=E.exchange(net(),"p","q","UDP");assert.equal(r.events.length,2);assert.equal(r.events[0].proto,"UDP")});
test("No network sockets",()=>{const s=require("fs").readFileSync(require.resolve("../app/src/main/assets/engine.js"),"utf8");assert.ok(!/fetch\(|WebSocket|XMLHttpRequest|require\(["']net/.test(s))});
console.log(count+" engine checks passed");
