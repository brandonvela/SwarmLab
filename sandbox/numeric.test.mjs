import test from 'node:test'
import assert from 'node:assert/strict'
import {evaluate, score} from './numeric.mjs'
import tasks from '../benchmarks/expressions.json' with { type: 'json' }
test('reject nonnumeric and out-of-scope code',()=>{
  for(const s of ['process.exit()', 'x.foo','1/0','x>2','while(true){}','x;1','x**x','x=4','0'.repeat(181)])assert.throws(()=>evaluate(s,2))
})
for(const [name,formula] of Object.entries({shipping:'x>=5000?0:599',clamp:'x<0?0:x>100?100:x',overtime:'x<=40?20*x:800+30*(x-40)'})){
  test(name+' reference passes',()=>assert.ok(score(formula,tasks[name].slice(1).flat()).every(t=>t.pass)))
}
