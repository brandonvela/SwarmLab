import React, { useState } from 'react'
import replay from '../benchmarks/v08/replay.json'
import live from '../benchmarks/v08/live/report.json'

const labels = { 'llama3.2': 'Llama 3.2', 'qwen3:8b': 'Qwen3 8B' }
const seconds = ms => (ms / 1000).toFixed(1) + 's'

export function Routing() {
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
