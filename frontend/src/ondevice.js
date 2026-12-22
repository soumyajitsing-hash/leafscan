// Step 12: offline mode. Runs the same model in the browser with ONNX Runtime
// Web, plus the same "not sure" checks as the server. Heatmap and severity
// are server-only for now.
import * as ort from 'onnxruntime-web/wasm'
import { asset, DEMO } from './config.js'

// The demo page is hosted where .onnx files are not served, so the demo build
// ships the same model as base64 inside model/model.json (see scripts/demo-post.mjs).
async function modelSource() {
  if (!DEMO) return asset('model/model.onnx')
  const { base64 } = await (await fetch(asset('model/model.json'))).json()
  const bin = atob(base64)
  const bytes = new Uint8Array(bin.length)
  for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i)
  return bytes
}

const SIZE = 224
const MIN_CONFIDENCE = 0.6 // same as backend/inference.py
const MIN_PLANT_FRACTION = 0.1

ort.env.wasm.wasmPaths = asset('ort/') // served from public/ort, so it works offline
ort.env.wasm.numThreads = 1

let sessionPromise = null
let classes = null

export function loadModel() {
  if (!sessionPromise) {
    sessionPromise = (async () => {
      classes = await (await fetch(asset('model/classes.json'))).json()
      return ort.InferenceSession.create(await modelSource(), { executionProviders: ['wasm'] })
    })()
    sessionPromise.catch(() => { sessionPromise = null })
  }
  return sessionPromise
}

async function toPixels(file) {
  const bmp = await createImageBitmap(file)
  const canvas = document.createElement('canvas')
  canvas.width = SIZE
  canvas.height = SIZE
  const ctx = canvas.getContext('2d', { willReadFrequently: true })
  ctx.imageSmoothingQuality = 'high'
  ctx.drawImage(bmp, 0, 0, SIZE, SIZE) // stretch, like the server's resize
  const raw = ctx.getImageData(0, 0, SIZE, SIZE).data
  // blurred copy for the leaf check (same idea as the server's Gaussian blur)
  ctx.filter = 'blur(3px)'
  ctx.drawImage(canvas, 0, 0)
  const blurred = ctx.getImageData(0, 0, SIZE, SIZE).data
  bmp.close?.()
  return { raw, blurred }
}

function plantFraction(px) {
  let plant = 0
  for (let i = 0; i < px.length; i += 4) {
    const r = px[i] / 255, g = px[i + 1] / 255, b = px[i + 2] / 255
    const max = Math.max(r, g, b), min = Math.min(r, g, b), d = max - min
    let h = 0
    if (d) {
      if (max === r) h = 60 * (((g - b) / d) % 6)
      else if (max === g) h = 60 * ((b - r) / d + 2)
      else h = 60 * ((r - g) / d + 4)
    }
    if (h < 0) h += 360
    const s = max ? d / max : 0
    if (h >= 15 && h <= 170 && s >= 0.18 && max >= 0.12) plant++
  }
  return plant / (px.length / 4)
}

const pretty = (name) => {
  const [crop, disease = ''] = name.split('___')
  return { crop: crop.replace(/_/g, ' ').replace(/,/g, ''), disease: disease.replace(/_/g, ' ') }
}

export async function predictOnDevice(file) {
  const session = await loadModel()
  const { raw, blurred } = await toPixels(file)
  const input = new Float32Array(SIZE * SIZE * 3)
  for (let i = 0, j = 0; i < raw.length; i += 4) {
    input[j++] = raw[i]
    input[j++] = raw[i + 1]
    input[j++] = raw[i + 2]
  }
  const feeds = { [session.inputNames[0]]: new ort.Tensor('float32', input, [1, SIZE, SIZE, 3]) }
  const out = await session.run(feeds)
  const probs = Array.from(out[session.outputNames[0]].data)
  const order = probs.map((p, i) => [p, i]).sort((a, b) => b[0] - a[0])
  const [conf, top] = order[0]
  const frac = plantFraction(blurred)

  let status = 'ok', reason_code = null
  if (frac < MIN_PLANT_FRACTION) { status = 'not_sure'; reason_code = 'not_leaf' }
  else if (conf < MIN_CONFIDENCE) { status = 'not_sure'; reason_code = 'low_confidence' }

  const label = classes[top]
  const { crop, disease } = pretty(label)
  return {
    status, reason_code, label, crop, disease,
    is_healthy: disease.toLowerCase() === 'healthy',
    confidence: conf,
    top3: order.slice(0, 3).map(([p, i]) => ({ label: classes[i], ...pretty(classes[i]), confidence: p })),
    plant_fraction: frac,
    severity: null,
    offline: true,
  }
}
