import { cases } from './cases.mjs'
import { extended } from './extended.mjs'
import { grade } from './grade.mjs'
import { writeFileSync } from 'node:fs'
const model = process.env.MODEL
async function request(prompt) {
  const start = Date.now()
  const response = await fetch('http://127.0.0.1:18472/v1/chat/completions', {
    method: 'POST',
    signal: AbortSignal.timeout(180000),
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      model,
      temperature: 0,
      max_tokens: 480,
      messages: [
        {
          role: 'system',
          content:
            'Output raw JavaScript only. Write one self-contained function solve(input) returning the requested value. No imports, no markdown, no examples.',
        },
        { role: 'user', content: prompt },
      ],
    }),
  })
  if (!response.ok) throw Error('Inference failed: ' + response.status)
  const data = await response.json()
  const raw = data.choices[0].message.content.trim()
  const code = raw.match(/```(?:javascript|js)?\s*([\s\S]*?)```/i)?.[1] ?? raw
  return {
    code,
    ms: Date.now() - start,
    tokens: data.usage.total_tokens,
    finish: data.choices[0].finish_reason,
  }
}
for (const [name, [spec, examples, hidden]] of Object.entries(
  process.env.EXTENDED ? extended : cases,
)) {
  const prompt =
    spec + ' Examples [input, expected]: ' + JSON.stringify(examples)
  console.log('draft', model, name)
  const draft = await request(prompt)
  draft.examples = grade(draft.code, examples)
  const failed = draft.examples.filter((t) => !t.pass)
  if (failed.length) console.log('repair', model, name)
  const repair = failed.length
    ? await request(
        prompt +
          '\nFix this implementation:\n' +
          draft.code +
          '\nPublic failures: ' +
          JSON.stringify(failed).slice(0, 500),
      )
    : null
  if (repair) repair.examples = grade(repair.code, examples)
  for (const attempt of [draft, repair].filter(Boolean))
    attempt.hidden = grade(attempt.code, hidden)
  const result = { name, model, draft, repair }
  writeFileSync(
    process.env.BATCH + '/' + model.replace(':', '-') + '-' + name + '.json',
    JSON.stringify(result, null, 2) + '\n',
  )
  console.log(
    model,
    name,
    draft.hidden.filter((t) => t.pass).length,
    repair?.hidden.filter((t) => t.pass).length ?? '-',
  )
}
