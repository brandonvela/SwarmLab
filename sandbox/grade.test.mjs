import test from 'node:test'
import assert from 'node:assert/strict'
import cases from '../benchmarks/original.json' with { type: 'json' }
import { grade } from './grade.mjs'
const refs = {
  intervals:
    'return input.sort((a,b)=>a[0]-b[0]).reduce((out,p)=>{const last=out[out.length-1];if(last&&last[1]>=p[0])last[1]=Math.max(last[1],p[1]);else out.push(p);return out},[])',
  inventory:
    'const m=new Map;for(const {sku,qty} of input)m.set(sku,(m.get(sku)||0)+qty);return [...m]',
  versions:
    'const [a,b]=input.map(v=>v.split(".").map(Number));for(let i=0;i<Math.max(a.length,b.length);i++){const d=(a[i]||0)-(b[i]||0);if(d)return Math.sign(d)}return 0',
  windows:
    'let s=0,out=[];const {values:v,k}=input;for(let i=0;i<v.length;i++){s+=v[i];if(i>=k)s-=v[i-k];if(i>=k-1)out.push(s)}return out',
}
for (const [name, [, examples, hidden]] of Object.entries(cases)) {
  test(name + ' reference', () =>
    assert.ok(
      grade('function solve(input){' + refs[name] + '}', [
        ...examples,
        ...hidden,
      ]).every((t) => t.pass),
    ),
  )
}
test('no host APIs', () =>
  assert.ok(
    grade(
      'function solve(){return [typeof process,typeof require,typeof fetch]}',
      [[0, ['undefined', 'undefined', 'undefined']]],
    )[0].pass,
  ))
test('interrupt infinite loops and catch invalid answers', () => {
  for (const code of [
    'function solve(){while(true){}}',
    'bad syntax',
    'function solve(){}',
  ])
    assert.equal(grade(code, [[1, 1]])[0].pass, false)
})
