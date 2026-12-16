import { readFileSync } from 'node:fs'
import { score } from './numeric.mjs'
const { expression, tests } = JSON.parse(readFileSync(0, 'utf8'))
process.stdout.write(JSON.stringify(score(expression, tests)))
