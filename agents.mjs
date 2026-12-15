import { readFileSync, writeFileSync, renameSync } from 'node:fs'
import { extended, refs } from './extended.mjs'
import { grade } from './grade.mjs'
const model = process.env.MODEL
const dir = process.env.BATCH
const tasks = ['dedupe', 'words', 'median']
const allPass = (a) => a.every((t) => t.pass)
for (const name of tasks) {
  const file = dir + '/' + name + '.json'
  const r =
    model === 'llama3.2' ? { name, steps: [] } : JSON.parse(readFileSync(file))
  const [spec, examples, hidden] = extended[name]
  const text =
    spec +
    ' One input per call. Examples [input,expected]: ' +
    JSON.stringify(examples)
  function save(stage) {
    r.stage = stage
    writeFileSync(file + '.tmp', JSON.stringify(r, null, 2) + '\n')
    renameSync(file + '.tmp', file)
    console.log(model, name, stage)
  }
  async function ask(role, prompt, cap = 120) {
    save(role)
    const start = Date.now()
    const resp = await fetch('http://127.0.0.1:18472/v1/chat/completions', {
      method: 'POST',
      signal: AbortSignal.timeout(180000),
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        model,
        ...(role === 'tester'
          ? {
              response_format: {
                type: 'json_schema',
                json_schema: {
                  name: 'tests',
                  schema: {
                    type: 'array',
                    minItems: 3,
                    maxItems: 3,
                    items:
                      name === 'words'
                        ? { type: 'string', maxLength: 20 }
                        : {
                            type: 'array',
                            maxItems: 5,
                            items: { type: 'integer' },
                          },
                  },
                },
              },
            }
          : {}),
        temperature: 0,
        max_tokens: cap,
        messages: [
          {
            role: 'system',
            content:
              'You are the ' +
              role +
              '. Follow the requested output format exactly, without markdown.',
          },
          {
            role: 'user',
            content: (role === 'tester' ? spec : text) + '\n' + prompt,
          },
        ],
      }),
    })
    if (!resp.ok) throw Error('Inference failed ' + resp.status)
    const data = await resp.json()
    const output = data.choices[0].message.content
      .trim()
      .replace(/^```(?:js|javascript|json)?\s*|\s*```$/g, '')
    r.steps.push({
      role,
      model,
      output,
      ms: Date.now() - start,
      tokens: data.usage.total_tokens,
    })
    return output
  }
  if (model === 'llama3.2') {
    const raw = await ask(
      'tester',
      'Propose three distinct short edge-case inputs, no answers. Output only a JSON array of three ' +
        (name === 'words' ? 'strings.' : 'arrays of integers.'),
    )
    let inputs = []
    try {
      inputs = JSON.parse(raw)
    } catch {}
    const valid = (x) =>
      name === 'words'
        ? typeof x === 'string' && x.length < 100
        : Array.isArray(x) &&
          x.length < 30 &&
          x.every((n) => Number.isSafeInteger(n) && Math.abs(n) < 10000)
    const seen = new Set(examples.map(([x]) => JSON.stringify(x)))
    r.tests = []
    if (Array.isArray(inputs))
      for (const x of inputs.slice(0, 3)) {
        const key = JSON.stringify(x)
        if (!valid(x) || seen.has(key)) continue
        seen.add(key)
        r.tests.push([x, refs[name](structuredClone(x))])
      }
    save('queued')
    continue
  }
  const plan = await ask(
    'planner',
    'Give an implementation plan and edge cases in under 40 words.',
  )
  const instruction =
    'Return only JavaScript function solve(input), no imports. Plan: ' + plan
  const draft = await ask('coder', instruction, 360)
  const visible = [...examples, ...r.tests]
  const checks = grade(draft, visible)
  const failures = checks.filter((t) => !t.pass)
  const verdict = await ask(
    'reviewer',
    'Review this code against the specification. Reply PASS or FIX followed by one sentence.\n' +
      draft +
      '\nFailures: ' +
      JSON.stringify(failures).slice(0, 400),
  )
  let code = draft
  if (failures.length || /^FIX/i.test(verdict)) {
    const patch = await ask(
      'repair',
      instruction +
        '\nFix this draft:\n' +
        draft +
        '\nReview: ' +
        verdict +
        '\nFailures: ' +
        JSON.stringify(failures).slice(0, 400),
      360,
    )
    if (allPass(grade(patch, visible))) code = patch
  }
  r.code = code
  r.checks = grade(code, visible)
  r.before = grade(draft, hidden)
  r.after = grade(code, hidden)
  r.overlap = r.tests.filter(([x]) =>
    hidden.some(([y]) => JSON.stringify(x) === JSON.stringify(y)),
  ).length
  writeFileSync(dir + '/' + name + '.js.txt', code + '\n')
  save('complete')
}
