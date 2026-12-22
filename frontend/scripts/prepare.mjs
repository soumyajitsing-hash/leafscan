// Copies files the app needs at runtime into public/ (run before dev/build):
//  - ONNX Runtime WebAssembly files -> public/ort/   (offline model runtime)
//  - treatment text (en/hi/bn)      -> public/data/  (works offline)
// The model itself is exported by ml/export_web.py into public/model/.
import { copyFileSync, mkdirSync, existsSync } from 'node:fs'

const ort = 'node_modules/onnxruntime-web/dist/'
mkdirSync('public/ort', { recursive: true })
for (const f of ['ort-wasm-simd-threaded.wasm', 'ort-wasm-simd-threaded.mjs'])
  copyFileSync(ort + f, 'public/ort/' + f)

mkdirSync('public/data', { recursive: true })
for (const l of ['en', 'hi', 'bn']) {
  const src = `../backend/data/treatments${l === 'en' ? '' : '.' + l}.json`
  copyFileSync(src, `public/data/treatments.${l}.json`)
}
if (!existsSync('public/model/model.onnx'))
  console.warn('public/model/model.onnx missing: run `python ml/export_web.py` for offline mode')
console.log('prepared public/ort and public/data')
