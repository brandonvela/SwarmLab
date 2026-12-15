import {readFileSync,writeFileSync,readdirSync} from 'node:fs'
import {tasks} from './lab.mjs'
import assert from 'node:assert/strict'
const dir=process.argv[2]||'benchmarks/v02'
const escape=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;')
const count=a=>a.hidden.filter(t=>t.pass).length
const columns=['llama3.2','qwen3:8b'].map(model=>{
  const rows=Object.keys(tasks).map(name=>{
    const prefix=model.replace(':','-')+'-'+name+'-'
    const file=readdirSync(dir).filter(f=>f.startsWith(prefix)&&f.endsWith('.json')).sort().at(-1)
    assert(file,'Missing trace: '+prefix)
    const r=JSON.parse(readFileSync(dir+'/'+file))
    assert.equal(r.spec,tasks[name][0])
    for(const a of [r.draft,r.review]){
      assert.equal(a.model,model)
      assert.deepEqual(a.hidden.map(t=>[t.x,t.expected]),tasks[name][2])
    }
    return r
  })
  const sum=fn=>rows.reduce((n,r)=>n+fn(r),0)
  const total=sum(r=>r.review.hidden.length)
  const score=sum(r=>count(r.review))
  const time=sum(r=>r.draft.ms+r.review.ms)
  const tokens=sum(r=>r.draft.tokens+r.review.tokens)
  const solved=sum(r=>Number([...r.review.examples,...r.review.hidden].every(t=>t.pass)))
  console.log({model,score,total,solved,time,tokens,draft:sum(r=>count(r.draft))})
  return `<section><h2>${model==='llama3.2'?'Llama 3.2':'Qwen3 8B'}</h2>
  <strong>${score}/${total}</strong> hidden checks after review
  <div class="track"><div style="width:${score/total*100}%"></div></div>
  <p>${solved} of ${rows.length} tasks solved · ${(time/1000).toFixed(2)} s · ${tokens} tokens</p>
  ${rows.map(r=>`<details><summary>${r.name} <b>${count(r.draft)} → ${count(r.review)} / ${r.review.hidden.length}</b></summary><p>${escape(r.spec)}</p>
  ${['draft','review'].map(role=>`<small>${role} · ${r[role].ms} ms</small><code>${escape(r[role].expression)}</code>${r[role].hidden.filter(t=>!t.pass).map(t=>`<div class="fail">x = ${t.x} · expected ${t.expected}, got ${escape(t.error??t.actual)}</div>`).join('')}`).join('')}</details>`).join('')}</section>`
})
writeFileSync('comparison.html',`<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>SwarmLab • Model comparison</title>
<style>body{background:#101923;color:#edf3fb;max-width:990px;margin:6% auto;padding:0 4%;font:16px/1.55 system-ui}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,365px),1fr));gap:18px}section{background:#192733;border-radius:18px;padding:24px;--c:#70ded1}section+section{--c:#c1adff}strong,h1{font-size:clamp(34px,4vw,48px);letter-spacing:-.04em}strong,code{color:var(--c)}h2{margin:0}.track{background:#344756;border-radius:5px;overflow:hidden}.track div{background:var(--c);height:8px}small,p{color:#b8cbd8}summary{padding:14px 0;cursor:pointer;border-top:1px solid #405360;text-transform:capitalize}b{float:right}code{display:block;overflow-wrap:anywhere;margin-bottom:12px}.fail{color:#ffbfa5;font-size:14px}</style>
<small>SWARMLAB &nbsp; / &nbsp; 0.2 &nbsp; • &nbsp; M1 PRO &nbsp; / &nbsp; CPU</small>
<h1>Two models, three tasks</h1><p>Draft → review. Expand a task to inspect both formulas and failed checks.</p><main>${columns.join('')}</main>
<p>One trial per model. Each task has two public examples and four or five hidden checks. A solved task passes both sets after review. Time covers six requests per model, excluding server startup. Tokens include prompts and responses, counted by each model’s tokenizer.</p>`)
