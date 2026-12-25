const fs=require("fs");const html=fs.readFileSync(process.argv[2],"utf8");
const js=[...html.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)].map(m=>m[1]).join("\n");
if(!js.trim()){console.log("SIN SCRIPT");process.exit(0)}
const ctx2d=new Proxy({},{get:(t,k)=>k in t?t[k]:(k==="measureText"?()=>({width:10}):k==="createLinearGradient"||k==="createRadialGradient"?()=>({addColorStop(){}}):()=>{}),set:(t,k,v)=>(t[k]=v,true)});
const els={};const mk=id=>els[id]||(els[id]={id,innerText:"",textContent:"",innerHTML:"",style:{},width:400,height:400,classList:{add(){},remove(){},toggle(){},contains:()=>false},getContext:()=>ctx2d,addEventListener(){},removeEventListener(){},appendChild(){},removeChild(){},getBoundingClientRect:()=>({left:0,top:0,width:400,height:400}),setAttribute(){},focus(){}});
const keyH=[];let timers=[],rafs=[],loadH=[];
global.window=global;global.document={getElementById:mk,querySelector:s=>mk(s),querySelectorAll:()=>[],createElement:()=>mk("x"+Math.random()),body:mk("body"),
 addEventListener:(e,f)=>{if(e.startsWith("key"))keyH.push(f);if(e==="DOMContentLoaded")loadH.push(f)},removeEventListener(){},documentElement:mk("html"),head:mk("head")};
global.addEventListener=(e,f)=>{if(e.startsWith("key"))keyH.push(f);if(e==="load")loadH.push(f)};global.removeEventListener=()=>{};
global.setInterval=(f)=>{timers.push(f);return timers.length};global.clearInterval=()=>{timers=[]};
global.setTimeout=(f)=>{f&&rafs.push(f);return 1};global.clearTimeout=()=>{};
global.requestAnimationFrame=f=>{rafs.push(f);return 1};global.cancelAnimationFrame=()=>{};
global.alert=m=>console.log("ALERT:",m);global.localStorage={getItem:()=>null,setItem(){}};global.performance={now:()=>Date.now()};
let t=0;const now0=Date.now;Date.now=()=>now0()+(t+=200);
const press=k=>keyH.forEach(f=>f({key:k,code:k===" "?"Space":k,keyCode:{ArrowUp:38,ArrowDown:40,ArrowLeft:37,ArrowRight:39," ":32}[k],preventDefault(){}}));
const tick=n=>{for(let i=0;i<n;i++){timers.forEach(f=>f());const r=rafs.splice(0);r.forEach(f=>f(Date.now()))}};
try{eval(js);loadH.forEach(f=>f());console.log("carga OK");
 press(" ");tick(2);press("ArrowRight");tick(3);press("ArrowUp");tick(30);
 press(" ");tick(3);press("ArrowLeft");tick(3);console.log("teclas y reinicio sin errores");
}catch(e){console.log("ERROR:",e.message)}