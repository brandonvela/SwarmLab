import { readFileSync } from 'node:fs'
import { verify } from './verify.mjs'
import { packageProject } from './export.mjs'
if (process.argv[2]) packageProject(process.argv[2])
else {
  const { files, extra } = JSON.parse(readFileSync(0, 'utf8'))
  console.log(JSON.stringify(verify(files, extra)))
}
