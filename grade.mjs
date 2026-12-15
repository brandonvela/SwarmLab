import { getQuickJS } from 'quickjs-emscripten'
import { isDeepStrictEqual } from 'node:util'
const engine = await getQuickJS()
export function grade(code, tests) {
  return tests.map(([input, expected]) => {
    const vm = engine.newContext()
    try {
      vm.runtime.setMemoryLimit(16 * 1024 * 1024)
      vm.runtime.setMaxStackSize(256 * 1024)
      const end = Date.now() + 250
      vm.runtime.setInterruptHandler(() => Date.now() > end)
      const r = vm.evalCode(
        '"use strict";\n' +
          code +
          '\n;JSON.stringify(solve(' +
          JSON.stringify(input) +
          '))',
      )
      if (r.error) {
        r.error.dispose()
        return {
          input,
          expected,
          error: 'Exception, invalid syntax or resource limit',
          pass: false,
        }
      }
      try {
        const actual = JSON.parse(vm.getString(r.value))
        return {
          input,
          expected,
          actual,
          pass: isDeepStrictEqual(actual, expected),
        }
      } finally {
        r.value.dispose()
      }
    } catch {
      return { input, expected, error: 'Invalid JSON output', pass: false }
    } finally {
      vm.dispose()
    }
  })
}
