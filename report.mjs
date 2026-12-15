import {readFileSync,readdirSync,writeFileSync} from 'node:fs'
const escape=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;')
const load=dir=>readdirSync(dir).filter(f=>f.endsWith('.json')).map(f=>JSON.parse(readFileSync(dir+'/'+f)))
const initial=load('benchmarks/initial'), retry=load('benchmarks/retry')
const count=a=>a.hidden.filter(t=>t.pass).length
let html=`<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>SwarmLab · Review study</title>
<style>body{margin:5% auto;padding:0 5%;max-width:960px;background:#101921;color:#edf4fa;font:16px/1.55 system-ui}small,code{color:#81ddce}h1{font-size:clamp(32px,5vw,56px);line-height:1.1;letter-spacing:-.04em}section{background:#192630;border-radius:16px;padding:1px 22px 20px;margin:20px 0}summary{cursor:pointer;padding:12px 0;border-top:1px solid #40505b}b{float:right}code{overflow-wrap:anywhere}p{color:#bccbd5}.bad{color:#ffb39b}</style>
<small>SWARMLAB &nbsp; / &nbsp; 01 &nbsp; • &nbsp; LLAMA 3.2 &nbsp; • &nbsp; LOCAL CPU</small>
<h1>Does a second pass help?</h1><p>Hidden tests passed · 3 small tasks · 1 run per strategy. Expand any row to inspect the generated formula and its failures.</p>`
const groups=['Coder','Review with draft','Independent retry on failure']
const rows=retry.map(r=>[r.draft,initial.find(i=>i.name===r.name).review,r.review])
html+=groups.map((g,i)=>'<div>'+g+'<b>'+rows.reduce((n,r)=>n+count(r[i]),0)+'/14</b></div>').join('')
retry.forEach((r,k)=>{
 html+='<section><h2>'+escape(r.name)+'</h2><p>'+escape(r.spec)+'</p>'
 rows[k].forEach((a,i)=>{
 html+='<details><summary>'+groups[i]+'<b>'+count(a)+' / '+a.hidden.length+'</b></summary><code>'+escape(a.expression)+'</code><p>'+a.ms+' ms · '+a.tokens+' tokens for this call</p>'
 for(const t of a.hidden)html+='<div class="'+(t.pass?'':'bad')+'">'+(t.pass?'✓':'×')+' Input '+t.x+' → '+escape(t.error??t.actual)+' (expected '+t.expected+')</div>'
 html+='</details>'
 })
 html+='</section>'
})
writeFileSync('report.html',html)
