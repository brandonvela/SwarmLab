import React, { useEffect, useState } from 'react'
export function Generation() {
  const [job, show] = useState(null)
  useEffect(() => {
    if (window.snapshot) return
    const update = () =>
      fetch('/api/project')
        .then((r) => r.json())
        .then(show)
        .catch(() => show(null))
    update()
    const timer = setInterval(update, 2500)
    return () => clearInterval(timer)
  }, [])
  if (!job) return null
  const { stage, steps, checks } = job
  return (
    <section style={{ marginTop: 20 }}>
      <nav>
        <strong>Task manager · {job.model}</strong>
        <small>{stage}</small>
      </nav>
      <p>Python orchestration · QuickJS checks · SQLite storage</p>
      <div className="stats">
        {steps.map((s) => (
          <label key={s.role}>
            {s.role} · {(s.ms / 1000).toFixed(1)}s
          </label>
        ))}
      </div>
      {checks && (
        <p>
          {checks.total - checks.failed.length} of {checks.total} checks passed.{' '}
          {checks.failed.join(', ')}
        </p>
      )}
      {stage === 'verified' && (
        <a
          style={{ color: 'var(--mint)' }}
          href="http://127.0.0.1:8060"
          target="_blank"
          rel="noreferrer"
        >
          Open local task app ↗
        </a>
      )}
    </section>
  )
}
