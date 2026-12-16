import { PythonTrack } from './python.jsx'
import { Routing } from './routing.jsx'
import { Generation } from './generation.jsx'
import { Agents } from './agents.jsx'
import React, { useState, useEffect } from 'react'
import { createRoot } from 'react-dom/client'
import extended from '../benchmarks/tasks.json'
const models = { 'llama3.2': 'Llama 3.2', 'qwen3:8b': 'Qwen3 8B' }
const count = (t) => t.filter((x) => x.pass).length
const final = (r) => r.repair || r.draft
const solved = (r) =>
  [...final(r).examples, ...final(r).hidden].every((t) => t.pass)
function Card({ name, rows }) {
  const calls = rows.flatMap((r) => [r.draft, r.repair].filter(Boolean))
  const tests = rows.flatMap((r) => final(r).hidden)
  const score = count(tests)
  return (
    <article>
      <div className="line">
        <b>{name}</b>
        <label>{rows.length} / 20 tasks</label>
      </div>
      <h2>
        {tests.length ? Math.round((100 * score) / tests.length) + '%' : '—'}{' '}
        <span>
          {score}/{tests.length} hidden checks passed
        </span>
      </h2>
      <div className="meter">
        {Object.keys(extended).map((k) => {
          const row = rows.find((r) => r.name === k)
          const pct = row ? count(final(row).hidden) * 20 : 0
          return (
            <div
              key={k}
              title={k + ' · ' + (row ? pct + '%' : 'pending')}
              style={
                row
                  ? {
                      background:
                        'linear-gradient(0deg,var(--accent) ' +
                        pct +
                        '%, #674941 ' +
                        pct +
                        '%)',
                    }
                  : {}
              }
            />
          )
        })}
      </div>
      <div className="stats">
        <div>{rows.filter(solved).length} solved</div>
        <div>{calls.length - rows.length} repairs</div>
        <div>{(calls.reduce((n, a) => n + a.ms, 0) / 1000).toFixed(1)} s</div>
        <div>
          {calls.reduce((n, a) => n + a.tokens, 0).toLocaleString()} tokens
        </div>
      </div>
    </article>
  )
}
function Result({ r }) {
  return (
    <details>
      <summary>
        <strong>{r.name}</strong>
        <span>{models[r.model]}</span>
        <label>{r.repair ? 'repaired' : 'draft'}</label>
        <b className={solved(r) ? 'tag' : ''}>{count(final(r).hidden)}/5</b>
      </summary>
      <p>{extended[r.name][0]}</p>
      {[r.draft, r.repair].filter(Boolean).map((a, i) => (
        <div key={i}>
          <small>
            {i ? 'Repair' : 'Draft'} · {a.ms} ms · {a.tokens} tokens
          </small>
          <pre>{a.code}</pre>
          {[...a.examples, ...a.hidden]
            .filter((t) => !t.pass)
            .map((t, j) => (
              <div className="err" key={j}>
                Input {JSON.stringify(t.input)} · expected{' '}
                {JSON.stringify(t.expected)} · got{' '}
                {t.error || JSON.stringify(t.actual)}
              </div>
            ))}
        </div>
      ))}
    </details>
  )
}
function App() {
  const [data, set] = useState(window.snapshot || { rows: [], events: [] }),
    [offline, fail] = useState(false),
    [model, filter] = useState(''),
    [errors, toggle] = useState(false)
  useEffect(() => {
    if (window.snapshot) return
    async function update() {
      try {
        let r = await fetch('/api/trial', { cache: 'no-store' })
        if (!r.ok) throw Error()
        set(await r.json())
        fail(false)
      } catch {
        fail(true)
      }
    }
    update()
    let t = setInterval(update, 2000)
    return () => clearInterval(t)
  }, [])
  const { rows, events } = data
  const visible = rows
    .filter((r) => (!model || model === r.model) && (!errors || !solved(r)))
    .reverse()
  return (
    <>
      <header>
        <strong>
          <i>✳</i> SwarmLab <span>/ 1.0</span>
        </strong>
        <small>
          {offline
            ? 'Disconnected'
            : rows.length === 40
              ? 'Trial complete'
              : events.length
                ? 'Monitoring'
                : 'Waiting'}{' '}
          · JS {rows.length}/40
        </small>
      </header>
      <PythonTrack />
      <Routing />
      <Generation />
      <Agents />
      <h1>Function benchmark</h1>
      <p>
        Local CPU · 20 tasks per model · One repair allowed after a failed
        example
      </p>
      <div className="grid">
        {Object.entries(models).map(([k, v]) => (
          <Card key={k} name={v} rows={rows.filter((r) => r.model === k)} />
        ))}
      </div>
      <main>
        <section>
          <nav>
            <strong>Results ({visible.length})</strong>
            <select
              aria-label="Model"
              value={model}
              onChange={(e) => filter(e.target.value)}
            >
              <option value="">Both models</option>
              {Object.entries(models).map(([k, v]) => (
                <option key={k} value={k}>
                  {v}
                </option>
              ))}
            </select>
            <button aria-pressed={errors} onClick={() => toggle(!errors)}>
              Failures only
            </button>
          </nav>
          {visible.length ? (
            visible.map((r) => <Result key={r.model + r.name} r={r} />)
          ) : (
            <p>No matching results yet.</p>
          )}
        </section>
        <aside>
          <strong>{window.snapshot ? 'Recorded results' : 'Activity'}</strong>
          {(events.length ? events : rows.map((r) => r.model + ' ' + r.name))
            .slice(-10)
            .reverse()
            .map((line, i) => {
              const [a, b, c, d] = line.split(' '),
                done = !!models[a]
              return (
                <div className="event" key={i}>
                  <small>{models[done ? a : b]}</small>
                  <br />
                  {done
                    ? 'Graded'
                    : a === 'draft'
                      ? 'Generating'
                      : 'Repairing'}{' '}
                  · {done ? b : c}{' '}
                  {done && c && <i> · {d === '-' ? c : d}/5</i>}
                </div>
              )
            })}
        </aside>
      </main>
      <footer>
        Bars show hidden checks in task order. Expand a result to inspect the
        code and failed examples. Solved tasks pass both public and hidden
        checks. Time excludes model loading.
      </footer>
    </>
  )
}
createRoot(document.querySelector('#root')).render(<App />)
