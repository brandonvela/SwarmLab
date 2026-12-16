import vm from 'node:vm'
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
