import vm from 'node:vm'
import {mkdirSync,writeFileSync} from 'node:fs'
import {pathToFileURL} from 'node:url'

export const tasks = {
  shipping: ['Return shipping cost in cents. Orders of 5000 cents or more ship free. Otherwise charge 599 cents.', [[1200,599],[7500,0]], [[0,599],[4999,599],[5000,0],[5001,0]]],
  overtime: ['Pay 20 dollars per hour for the first 40 hours and 30 dollars per hour for hours beyond 40. Return total dollars.', [[5,100],[45,950]], [[0,0],[39,780],[40,800],[41,830],[60,1400]]],
  clamp: ['Clamp a percentage to the inclusive range 0 to 100. Preserve fractional values within the range.', [[-4,0],[150,100]], [[0,0],[0.5,0.5],[75,75],[100,100],[101,100]]]
}

// Restrict generated patches to numeric expressions. No calls, properties or statements.
export function evaluate(expr,x){
  if(typeof expr!=='string'||expr.length>180|| !/^(?:[0-9]+(?:\.[0-9]+)?|x|[ ()?:+*%<>-]|\/(?![*/])|===|>=|<=)+$/.test(expr.replace(/\d+/g,'1')) || /\*\*|\+\+|--/.test(expr)) throw Error('Unsupported expression')
  const y=vm.runInNewContext('('+expr+')',{x},{timeout:100,contextCodeGeneration:{strings:false,wasm:false}})
  if(!Number.isFinite(y)) throw Error('Expected finite number')
  return y
}
export function score(expr,tests){
  return tests.map(([x,expected])=>{
    try{const actual=evaluate(expr,x);return {x,expected,actual,pass:actual===expected}}
    catch(e){return {x,expected,error:e.message,pass:false}}
  })
}
async function ask(prompt){
  const start=performance.now()
  const model=process.env.MODEL||'llama3.2'
  const response=await fetch('http://127.0.0.1:'+(process.env.CPU==='1'?18472:11434)+'/v1/chat/completions',{
    method:'POST',headers:{'Content-Type':'application/json'},
    signal:AbortSignal.timeout(120000),
    body:JSON.stringify({model,temperature:0,max_tokens:160,response_format:{type:'json_object'},
      messages:[{role:'system',content:'Output only JSON: {"expression":"x + 1","reason":"short explanation"}. Write a single JavaScript numeric expression using x, numbers, arithmetic, comparisons and ternary ?: only. No functions, Math, assignments or Markdown.'},{role:'user',content:prompt}]})
  })
  const data=await response.json()
  if(!response.ok)throw Error(JSON.stringify(data.error))
  const raw=data.choices[0].message.content
  let answer
  try{answer=JSON.parse(raw)}catch{answer={expression:'',reason:'Invalid JSON',raw}}
  return {expression:answer?.expression??'',reason:answer?.reason,raw,model,ms:Math.round(performance.now()-start),tokens:data.usage?.total_tokens}
}
export async function run(name,agent=ask){
  const [spec,examples,hidden]=tasks[name]
  const prompt=spec+' Input x. Examples [x,expected]: '+JSON.stringify(examples)
  const draft=await agent('Coder: '+prompt)
  const feedback=score(draft.expression,examples)
  const review=await agent(process.env.BASELINE!=="1" && feedback.some(t=>!t.pass) ? 'Reviewer: The first implementation failed. Derive a fresh piecewise formula. Use x < lower ? value : x > upper ? value : value with numeric constants as appropriate. Check the input inside and outside each boundary. '+prompt : 'Reviewer: '+prompt+' Candidate: '+JSON.stringify(draft.expression)+' Example results: '+JSON.stringify(feedback)+' Check boundaries. Return the corrected expression or keep it unchanged if correct.')
  return {name,spec,draft:{...draft,examples:feedback,hidden:score(draft.expression,hidden)},review:{...review,examples:score(review.expression,examples),hidden:score(review.expression,hidden)}}
}
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){
  const name=process.argv[2]||'shipping'
  if(!Object.hasOwn(tasks,name))throw Error('Choose '+Object.keys(tasks))
  const result=await run(name)
  mkdirSync('runs',{recursive:true})
  const path='runs/'+(process.env.MODEL||'llama3.2').replace(':','-')+'-'+name+'-'+Date.now()+'.json'
  writeFileSync(path,JSON.stringify(result,null,2))
  for(const role of ['draft','review']){
    const a=result[role]
    console.log(role,a.expression,a.hidden.filter(t=>t.pass).length+'/'+a.hidden.length,'hidden tests',a.ms+'ms',a.tokens,'tokens')
  }
  console.log(path)
  if([...result.review.examples,...result.review.hidden].some(t=>!t.pass))process.exitCode=1
}
