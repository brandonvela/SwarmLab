import test from 'node:test'
import assert from 'node:assert/strict'
import {evaluate,run,tasks,score} from './lab.mjs'
test('reject nonnumeric and out-of-scope code',()=>{
  for(const s of ['process.exit()', 'x.foo','1/0','x>2','while(true){}','x;1','x**x','x=4','0'.repeat(181)])assert.throws(()=>evaluate(s,2))
})
for(const [name,formula] of Object.entries({shipping:'x>=5000?0:599',clamp:'x<0?0:x>100?100:x',overtime:'x<=40?20*x:800+30*(x-40)'})){
  test(name+' reference passes',()=>assert.ok(score(formula,tasks[name].slice(1).flat()).every(t=>t.pass)))
}
test('failed draft gets independent retry without hidden examples',async()=>{
  const prompts=[]
  const result=await run('shipping',async p=>({expression:prompts.push(p)===1?'42':'x<5000?599:0'}))
  assert.equal(prompts.length,2)
  assert.ok(prompts.every(p=>!p.includes('4999')))
  assert.ok(!prompts[1].includes('42'))
  assert.ok(result.review.hidden.every(t=>t.pass))
})
test('reviewer sees valid draft and boundary error is scored',async()=>{
  const prompts=[]
  const r=await run('shipping',async p=>{prompts.push(p);return {expression:'x<=5000?599:0'}})
  assert.ok(prompts[1].includes('x<=5000'))
  assert.equal(r.review.hidden.filter(t=>!t.pass).length,1)
})
