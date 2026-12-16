import React, { useState } from 'react'
import replay from '../benchmarks/v08/replay.json'
import live from '../benchmarks/v08/live/report.json'

const labels = { 'llama3.2': 'Llama 3.2', 'qwen3:8b': 'Qwen3 8B' }
const seconds = ms => (Math.round(ms / 100) / 10).toFixed(1) + 's'

function PreviousRouting() {
  const [data, setData] = useState(replay)
  const [index, setIndex] = useState(0)
  const row = data.rows[index]
  const small = row.first === 'llama3.2'
  return (
    <section style={{ marginTop: 20 }}>
      <nav>
        <strong>Model routing</strong>
        <div>
          {[replay, live].map(run => (
            <button key={run.mode} aria-pressed={data === run}
              onClick={() => { setData(run); setIndex(0) }}>
              {run === replay ? '20-task replay' : '3-task Mac run'}
            </button>
          ))}
        </div>
      </nav>
      <div style={{ overflowX: 'auto' }}>
        <table style={{ width: '100%', textAlign: 'right', whiteSpace: 'nowrap', borderSpacing: '12px 8px' }}>
          <thead><tr>
            <th style={{ textAlign: 'left' }}>Policy</th>
            <th>Solved</th><th>Hidden checks</th><th>Calls</th><th>Inference</th>
          </tr></thead>
          <tbody>{Object.entries(data.totals).map(([key, stats]) => (
            <tr key={key} style={{ color: key === 'Router' ? 'var(--mint)' : undefined }}>
              <td style={{ textAlign: 'left' }}>{labels[key] || key}</td>
              <td>{stats.solved}/{data.rows.length}</td><td>{stats.hidden}/{stats.checks}</td>
              <td>{stats.calls}</td><td>{seconds(stats.ms)}</td>
            </tr>
          ))}</tbody>
        </table>
      </div>
      <p>{data === replay
        ? 'Archived v0.4 outputs · Each prediction excludes the target task. Times omit model loading.'
        : 'Recorded on this Mac · ' + seconds(data.wall_ms) + ' elapsed including startup and grading.'}</p>
      <nav style={{ borderTop: '1px solid var(--edge)', paddingTop: 16 }}>
        <select aria-label="Inspect routing decision" value={index} onChange={e => setIndex(Number(e.target.value))}>
          {data.rows.map((item, i) => <option key={item.name} value={i}>{item.name}</option>)}
        </select>
        <strong>{labels[row.first]}{row.escalated && ' → Qwen3 8B'}</strong>
        <small>{row.hidden}/{row.checks} hidden · {seconds(row.ms)}</small>
      </nav>
      <p>On five similar tasks, Llama passed all public examples on {row.llama_hits}/5 first attempts
        and Qwen on {row.qwen_hits}/5. Estimated inference time was {seconds(row.cascade_ms)} starting
        with Llama and {seconds(row.direct_ms)} going straight to Qwen.</p>
      <p>{small ? (row.escalated ? 'Llama failed a public example, so Qwen tried the task.' :
        'Llama passed the public examples. No second model was called.') :
        (row.llama_hits < row.qwen_hits - 1 ? 'Qwen had a clear lead on public examples.' :
        'Starting with Llama offered no estimated time saving.')}</p>
      <small>Reference tasks · {row.peers.join(', ')}</small>
    </section>
  )
}

import archived from '../benchmarks/v09/replay.json'
import paired from '../benchmarks/v09/live/report.json'
import extra from '../benchmarks/v09/extra-inputs.json'

function Comparison({ data }) {
  const [selected, select] = useState(data.rows.find(row => row.path !== 'Qwen') || data.rows[0])
  const baseline = data.totals['qwen3:8b']
  const router = data.totals.Router
  const delta = router.hidden - baseline.hidden
  return <>
    <div className="grid">
      {Object.entries(data.totals).map(([key, stats]) =>
        <article key={key} style={{'--accent': key === 'Router' ? 'var(--mint)' : 'var(--violet)'}}>
          <b>{labels[key] || 'Qwen with Llama fallback'}</b>
          <h2>{stats.hidden}/{stats.checks} <span>hidden checks</span></h2>
          <small>{stats.solved}/{data.rows.length} solved · {stats.calls} calls · {seconds(stats.ms)} inference</small>
        </article>)}
    </div>
    <p><i>{delta > 0 ? '+' : ''}{delta} hidden checks</i> · {data === archived
      ? 'Replay of archived answers. On 100 additional inputs, the router passed ' +
        extra.totals.Router + ' and Qwen passed ' + extra.totals['qwen3:8b'] + '.'
      : 'Fresh calls on four previous failures and one control. This is a targeted comparison.'}</p>
    <nav>
      <select value={selected.name} aria-label="Compare task" onChange={event =>
        select(data.rows.find(item => item.name === event.target.value))}>
        {data.rows.map(row => <option key={row.name} value={row.name}>{row.name}</option>)}
      </select>
      <strong>{selected.path}</strong>
      <small>Router {selected.hidden}/5 · Qwen {selected.baseline.hidden}/5</small>
    </nav>
    <p>{selected.path === 'Qwen' ? 'Qwen passed both public examples on its first attempt.' :
      selected.path.endsWith('Llama') ? 'Qwen failed a public example. Llama passed both, so the router skipped the Qwen repair.' :
      'Both drafts failed a public example. Qwen retried with feedback on its own draft.'}</p>
    <small>Request times exclude model loading and grading. Shared calls count once per policy.</small>
  </>
}

export function Routing() {
  const [view, setView] = useState(0)
  return <>
    <section style={{marginTop: 20}}>
      <nav>
        <strong>Model routing · v0.9</strong>
        <div>{['20-task replay', '5-task Mac run'].map((text, i) =>
          <button key={text} aria-pressed={view === i} onClick={() => setView(i)}>{text}</button>)}</div>
      </nav>
      <Comparison key={view} data={view === 0 ? archived : paired} />
      <details style={{marginTop: 18}}>
        <summary>Previous router · v0.8</summary>
        <PreviousRouting />
      </details>
    </section>
  </>
}
