// Compatibility entry point for existing CI and Node commands.
import { execFileSync } from 'node:child_process'
execFileSync(process.env.PYTHON || 'python3', ['-m', 'swarmlab.reports', 'replay', ...process.argv.slice(2)], { stdio: 'inherit' })
