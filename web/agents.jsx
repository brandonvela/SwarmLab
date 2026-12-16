import React, { useState, useEffect } from 'react'
export function Agents() {
  const [rows, set] = useState(window.snapshot?.agents || [])
  const [name, select] = useState('dedupe')
  useEffect(() => {
    if (window.snapshot) return
    const load = () =>
      fetch('/api/agents', { cache: 'no-store' })
        .then((r) => r.json())
        .then(set)
        .catch(() => set([]))
    load()
    const timer = setInterval(load, 2000)
    return () => clearInterval(timer)
  }, [])
  const r = rows.find((a) => a.name === name) || rows[0]
  if (!r) return <p>Waiting for agent traces. Run npm run agents to start.</p>
  return (
    <section style={{ marginTop: 22 }}>
      <nav>
        <strong>Agent pilot</strong>
        <div>
          {rows.map((a) => (
            <button
              key={a.name}
              aria-pressed={a === r}
              onClick={() => select(a.name)}
            >
              {a.name}
            </button>
          ))}
        </div>
      </nav>
      <p>
        Llama proposes inputs → Qwen plans, writes and reviews → QuickJS checks
        the output.
      </p>
      <div className="line">
        <small>
          {r.name} · {r.stage}
        </small>
        <label>{r.tests?.length || 0} generated tests</label>
      </div>
      {r.after && (
        <p>
          Draft {r.before.filter((t) => t.pass).length}/5 → Final{' '}
          {r.after.filter((t) => t.pass).length}/5 · {r.overlap} overlapping
          inputs · {r.checks.filter((t) => t.pass).length}/{r.checks.length}{' '}
          visible checks
        </p>
      )}
      {r.steps.map((s, i) => (
        <details key={name + s.role}>
          <summary>
            <strong>
              {i + 1}. {s.role}
            </strong>
            <span>{s.model}</span>
            <label>{(s.ms / 1000).toFixed(1)}s</label>
          </summary>
          <pre>{s.output}</pre>
        </details>
      ))}
      {r.code && (
        <details>
          <summary>
            <strong>Selected function</strong>
          </summary>
          <pre>{r.code}</pre>
          {r.after
            .filter((t) => !t.pass)
            .map((t, i) => (
              <p key={i}>{JSON.stringify(t)}</p>
            ))}
        </details>
      )}
    </section>
  )
}
