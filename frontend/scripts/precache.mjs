// After `vite build`: list every file in dist/ so the service worker can
// cache the whole app (including the model) for offline use.
import { readdirSync, statSync, writeFileSync } from 'node:fs'
import { join, relative } from 'node:path'

const files = []
const walk = (d) => readdirSync(d).forEach((f) => {
  const p = join(d, f)
  statSync(p).isDirectory() ? walk(p) : files.push('/' + relative('dist', p).replaceAll('\\', '/'))
})
walk('dist')
// Vite also emits an unused copy of the ONNX wasm under assets/ (the app loads /ort/), so skip it
const list = files.filter((f) => !f.endsWith('.map') && f !== '/precache.json' && f !== '/sw.js' && !/^\/assets\/ort-wasm/.test(f))
writeFileSync('dist/precache.json', JSON.stringify({ version: Date.now(), files: list }))
console.log(`precache.json: ${list.length} files`)
