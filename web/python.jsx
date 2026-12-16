import React, { useState } from 'react'
import run from '../benchmarks/v10/report.json'

const names = { Router: 'Router', 'qwen3:8b': 'Qwen + repair', 'Llama draft': 'Llama draft' }

export function PythonTrack() {
  const [row, setRow] = useState(run.rows[0])
  return <>
    <h1>Python benchmark</h1>
    <p>Recorded on this Mac · Eight integer formulas · Two public examples and five hidden checks each</p>
    <div className="python-scores">
      {Object.entries(run.totals).map(([key, stats]) => <article key={key}>
        <b>{names[key]}</b>
        <h2>{stats.hidden}/{stats.checks} <span>hidden checks</span></h2>
        <div className="meter">
          {run.rows.map(task => {
            const hits = key === 'Router' ? task.hidden : key === 'qwen3:8b' ? task.baseline.hidden :
              task.attempts.at(-1).hidden.filter(t => t.pass).length
            return <div key={task.name} title={task.name + ' · ' + hits + '/5'}
              style={{background: 'linear-gradient(to top,var(--accent) ' + hits * 20 + '%, #37404f 0)'}} />
          })}
        </div>
        <small>{stats.solved}/8 solved · {stats.calls} calls · {(stats.ms / 1000).toFixed(1)}s</small>
      </article>)}
    </div>
    <section style={{marginTop: 16}}>
      <nav>
        <select aria-label="Python task" value={row.name}
          onChange={e => setRow(run.rows.find(t => t.name === e.target.value))}>
          {run.rows.map(task => <option key={task.name}>{task.name}</option>)}
        </select>
        <strong>{row.path}</strong><small>{row.hidden}/5 hidden</small>
      </nav>
      <p>{row.instruction}</p>
      {row.attempts.map((a, index) => {
        const failures = [...a.examples, ...a.hidden].filter(t => !t.pass)
        const label = a.model === 'llama3.2' ? 'Llama draft' : index ? 'Qwen repair' : 'Qwen draft'
        return <details key={row.name + index}>
          <summary><strong>{label}</strong><small>{7 - failures.length}/7 checks</small></summary>
          <pre>{a.code}</pre>
          {failures.map(t => <p key={t.input}>x = {t.input} · expected {t.expected} · got {t.error ?? t.actual}</p>)}
        </details>
      })}
      <p>Expand any answer to inspect its code. All drafts are shown for comparison. Scores and request times count only the calls each policy uses.</p>
    </section>
    <h1>JavaScript experiments</h1>
  </>
}
