// After the demo build: drop files the demo does not use and make index.html
// work from any folder (it is published as a static page, without the server).
import { readFileSync, writeFileSync, readdirSync, rmSync } from 'node:fs'

const out = 'dist-demo'
for (const f of readdirSync(`${out}/assets`)) if (f.startsWith('ort-wasm')) rmSync(`${out}/assets/${f}`)
rmSync(`${out}/sw.js`, { force: true })
// the demo host does not serve .onnx: pack the model as base64 JSON instead
const onnx = readFileSync(`${out}/model/model.onnx`)
writeFileSync(`${out}/model/model.json`, JSON.stringify({ format: 'onnx', base64: onnx.toString('base64') }))
rmSync(`${out}/model/model.onnx`)
for (const f of ['manifest.webmanifest', 'icon-512.png']) rmSync(`${out}/${f}`, { force: true })
let html = readFileSync(`${out}/index.html`, 'utf8')
html = html.replaceAll('href="/', 'href="./').replaceAll('src="/', 'src="./')
html = html.replace(/<link rel="manifest"[^>]*>\s*/, '')
html = html.replace('<title>LeafScan</title>',
  '<title>LeafScan demo</title>\n    <meta name="claude:search" content="LeafScan plant disease detection demo: tomato and potato leaf photo diagnosis in the browser, Hindi and Bengali">')
writeFileSync(`${out}/index.html`, html)
console.log('demo index.html ready')
