const vm=require('node:vm'),fs=require('node:fs'),assert=require('node:assert/strict'),path=require('node:path');
const html=fs.readFileSync(path.join(__dirname,'../app/src/main/assets/index.html'),'utf8');
const js=html.match(/<script>\s*(const I=[\s\S]*?)<\/script>/)[1];
const E=require('../app/src/main/assets/engine.js');
function stub(){return {innerHTML:'',textContent:'',value:'',style:{},classList:{toggle(){}},scrollTop:0,append(){},remove(){},querySelector(){return stub()},insertAdjacentHTML(){},addEventListener(){},setPointerCapture(){},scrollTo(){},focus(){},click(){},select(){},getScreenCTM(){return {inverse(){return {}}}},createSVGPoint(){return {matrixTransform(){return {x:0,y:0}}}}}}
const el=new Map(),data=new Map();
const doc={querySelector(s){if(s==='.toast')return null;if(!el.has(s))el.set(s,stub());return el.get(s)},querySelectorAll(){return []},body:stub(),createElement(){return stub()},execCommand(){return true}};
const ctx=vm.createContext({console,document:doc,window:{},ULAEngine:E,localStorage:{getItem:k=>data.get(k)||null,setItem:(k,v)=>data.set(k,v)},setTimeout:()=>1,clearTimeout(){},setInterval:()=>1,clearInterval(){},navigator:{},Blob,URL});
vm.runInContext(js,ctx);let count=0;const run=x=>vm.runInContext(x,ctx);function test(n,f){f();console.log("PASS",n);count++}
for(let route of ['home','projects','new','topology','router','switch','pc','cli','inspector','events','labs','settings'])test('route '+route,()=>{run('go('+JSON.stringify(route)+')');assert.equal(run('state.route'),route);assert.ok(doc.querySelector('#main').innerHTML.length>100)});
test('add & remove',()=>{run("go('topology');addDevice('pc')");assert.equal(run('state.nodes.length'),6);run('deleteNode()');assert.equal(run('state.nodes.length'),5)});
test('Ethernet + Fiber link',()=>{run("setTool('link');nodeClick('r0');nodeClick('p0')");assert.equal(run('state.links.length'),5);run("addDevice('fiber');nodeClick('r0');nodeClick('p1')");assert.equal(run('state.links.at(-1)[4]'),'fiber')});
test('realtime ping',()=>{run("state.mode='Realtime';sendTraffic('p0','r0','ICMP')");assert.equal(run('state.details.ok'),true);assert.ok(run('state.events.some(e=>e.detail==="Echo Reply")'));assert.equal(run('state.queue.length'),0)});
test('simulation queue',()=>{run("state.mode='Simulation';sendTraffic('p0','sv0','HTTP')");assert.ok(run('state.queue.length')>0);let k=run('state.queue.length');run('stepPacket()');assert.equal(run('state.queue.length'),k-1)});
test('CLI config',()=>{run("state.selected='r0';go('cli');command('enable');command('configure terminal');command('interface Fa0/0');command('ip address 192.168.1.99 255.255.255.0')");assert.equal(run("state.nodes.find(n=>n.id==='r0').ip"),'192.168.1.99');run("command('show ip interface brief')");assert.ok(run('state.cliLines.at(-1)').includes("192.168.1.99"))});
test('local project save',()=>{assert.equal(run('save()'),true);assert.ok(JSON.parse(data.get('ula-network-studio-v1')).nodes.length>=5)});
test('VLAN template',()=>{run("loadTemplate('VLAN')");assert.ok(run('state.nodes.some(n=>n.vlan===10)'));assert.ok(run('state.nodes.some(n=>n.vlan===20)'))});
test('empty topology configuration',()=>{run("loadTemplate('Bo‘sh');go('router')");assert.ok(doc.querySelector('#main').innerHTML.includes('Qurilma mavjud emas'))});
console.log(count+' UI state/markup checks passed (not Android UI)');
