import { readFileSync } from 'node:fs'
import { grade } from './grade.mjs'

const { code, tests } = JSON.parse(readFileSync(0, 'utf8'))
process.stdout.write(JSON.stringify(grade(code, tests)))
