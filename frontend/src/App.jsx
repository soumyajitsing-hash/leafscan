import { useEffect, useRef, useState } from 'react'
import { LANGS, cropName, strings } from './i18n.js'
import { loadModel, predictOnDevice } from './ondevice.js'
import Chat from './Chat.jsx'
import { DEMO, NO_SERVER, asset } from './config.js'

const pct = (x) => (x > 0 && x < 0.005 ? '<1%' : `${Math.round(x * 100)}%`)
const saved = (k, d) => { try { return localStorage.getItem(k) || d } catch { return d } }
const store = (k, v) => { try { localStorage.setItem(k, v) } catch { /* storage blocked */ } }

// sample leaves (PlantVillage test photos and one PlantDoc field photo, CC BY 4.0)
const SAMPLES = [
  { file: 'tomato_septoria.jpg', label: 'Tomato · Septoria' },
  { file: 'potato_late_blight.jpg', label: 'Potato · Late blight' },
  { file: 'tomato_healthy.jpg', label: 'Tomato · Healthy' },
  { file: 'field_tomato_late_blight.jpg', label: 'Field photo · tomato late blight' },
]

export default function App() {
  const [lang, setLang] = useState(() => saved('lang', 'en'))
  const [mode, setMode] = useState(() => (NO_SERVER ? 'device' : saved('mode', 'auto'))) // auto | device
  const [file, setFile] = useState(null)
  const [preview, setPreview] = useState(null)
  const [state, setState] = useState('idle') // idle | loading | done | error
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const [offline, setOffline] = useState('loading') // loading | ready | failed
  const [treatments, setTreatments] = useState({})
  const cameraRef = useRef(null)
  const uploadRef = useRef(null)
  const t = strings(lang)

  useEffect(() => { store('lang', lang); document.documentElement.lang = lang }, [lang])
  useEffect(() => { if (!NO_SERVER) store('mode', mode) }, [mode])
  useEffect(() => () => preview && URL.revokeObjectURL(preview), [preview])

  // get the on-device model ready in the background
  useEffect(() => {
    loadModel().then(() => setOffline('ready')).catch(() => setOffline('failed'))
  }, [])

  // treatment text for the chosen language (cached by the service worker)
  useEffect(() => {
    if (treatments[lang]) return
    fetch(asset(`data/treatments.${lang}.json`)).then((r) => r.json())
      .then((d) => setTreatments((x) => ({ ...x, [lang]: d }))).catch(() => {})
  }, [lang, treatments])

  function pick(e) {
    const f = e.target.files?.[0]
    e.target.value = ''
    if (!f) return
    setFile(f)
    setPreview(URL.createObjectURL(f))
    analyse(f)
  }

  async function analyse(f) {
    window.speechSynthesis?.cancel()
    setState('loading')
    setResult(null)
    setError('')
    try {
      let data
      if (mode === 'device') {
        data = await predictOnDevice(f)
      } else {
        try {
          data = await predictOnServer(f)
        } catch (err) {
          if (!err.network) throw err
          // no connection: fall back to the model on this device
          try { data = await predictOnDevice(f) } catch { throw new Error(t.offlineErr) }
        }
      }
      setResult(data)
      setState('done')
    } catch (err) {
      setError(err.message)
      setState('error')
    }
  }

  async function trySample(s) {
    const blob = await (await fetch(asset('samples/' + s.file))).blob()
    const f = new File([blob], s.file, { type: blob.type || 'image/jpeg' })
    setFile(f)
    setPreview(URL.createObjectURL(f))
    analyse(f)
  }

  function reset() {
    window.speechSynthesis?.cancel()
    setFile(null)
    setPreview(null)
    setResult(null)
    setState('idle')
  }

  const tr = treatments[lang] || treatments.en

  return (
    <div className="app">
      <header className="top">
        <img src={asset('icon-192.png')} alt="" className="logo" />
        <div className="title">
          <h1>LeafScan</h1>
          <p>{t.subtitle}</p>
        </div>
        <div className="langs" role="group" aria-label="Language">
          {LANGS.map((l) => (
            <button key={l.id} className={l.id === lang ? 'on' : ''} aria-pressed={l.id === lang}
              title={l.name} onClick={() => setLang(l.id)}>{l.label}</button>
          ))}
        </div>
      </header>

      {DEMO && <p className="demo-note">{t.demoNote}</p>}

      <main>
        {state === 'idle' && (
          <section className="card intro">
            <h2>{t.introTitle}</h2>
            <p>{t.introText}</p>
            <p className="crops">{t.worksFor} <strong>{t.tomato}</strong> {t.and} <strong>{t.potato}</strong> {t.leaves}</p>
          </section>
        )}

        {state === 'idle' && (
          <section className="card samples">
            <h3>{t.trySample}</h3>
            <div className="sample-row">
              {SAMPLES.map((s) => (
                <button key={s.file} onClick={() => trySample(s)} aria-label={s.label}>
                  <img src={asset('samples/' + s.file)} alt="" />
                  <span>{s.label}</span>
                </button>
              ))}
            </div>
            <p className="muted">{t.sampleNote}</p>
          </section>
        )}

        {preview && state !== 'idle' && (
          <section className="card">
            <ImageViewer t={t} preview={preview} result={result} loading={state === 'loading'} />
          </section>
        )}

        {state === 'loading' && <p className="status">{t.checking}</p>}

        {state === 'error' && (
          <section className="card banner bad">
            <strong>{t.error}</strong>
            <p>{error}</p>
            <button className="btn secondary" onClick={() => analyse(file)}>{t.tryAgain}</button>
          </section>
        )}

        {state === 'done' && result && <Result r={result} t={t} lang={lang} tr={tr} />}

        <div className="actions">
          {!DEMO && (
            <button className="btn primary" onClick={() => cameraRef.current.click()}>
              {state === 'idle' ? t.takePhoto : t.scanAnother}
            </button>
          )}
          <button className={`btn ${DEMO ? 'primary' : 'secondary'}`} onClick={() => uploadRef.current.click()}>
            {DEMO ? t.uploadDemo : t.upload}
          </button>
          {state !== 'idle' && <button className="btn link" onClick={reset}>{t.startOver}</button>}
        </div>
        <input ref={cameraRef} type="file" accept="image/*" capture="environment" hidden onChange={pick} />
        <input ref={uploadRef} type="file" accept="image/*" hidden onChange={pick} />

        <div className="settings">
          {!NO_SERVER && <span>{t.mode}:</span>}
          {!NO_SERVER && (
            <div className="seg" role="group" aria-label={t.mode}>
            <button className={mode === 'auto' ? 'on' : ''} aria-pressed={mode === 'auto'} onClick={() => setMode('auto')}>{t.auto}</button>
            <button className={mode === 'device' ? 'on' : ''} aria-pressed={mode === 'device'} onClick={() => setMode('device')}
              disabled={offline === 'failed'}>{t.onDevice}</button>
          </div>
          )}
          <span className={`dot ${offline}`}>
            {offline === 'ready' ? (DEMO ? t.modelReady : t.offlineReady) : offline === 'loading' ? t.offlineLoading : t.offlineFail}
          </span>
        </div>
      </main>

      <footer>{t.footer}</footer>
    </div>
  )
}

async function predictOnServer(f) {
  const body = new FormData()
  body.append('file', f)
  let res
  try {
    res = await fetch('/predict', { method: 'POST', body })
  } catch {
    const e = new Error('network'); e.network = true; throw e
  }
  const data = await res.json().catch(() => ({}))
  if (!res.ok) throw new Error(data.detail || `Server error (${res.status})`)
  return data
}

function ImageViewer({ t, preview, result, loading }) {
  const [view, setView] = useState('photo')
  useEffect(() => setView('photo'), [result])
  const views = [{ id: 'photo', label: t.photo, src: preview }]
  if (result?.heatmap_png && result.status === 'ok')
    views.push({ id: 'heat', label: t.heat, src: result.heatmap_png })
  if (result?.severity?.mask_png)
    views.push({ id: 'mask', label: t.mask, src: result.severity.mask_png })
  const current = views.find((v) => v.id === view) || views[0]

  return (
    <div className="viewer">
      <div className={`frame ${loading ? 'pulse' : ''}`}>
        <img src={current.src} alt={current.label} />
      </div>
      {views.length > 1 && (
        <div className="tabs" role="tablist">
          {views.map((v) => (
            <button key={v.id} role="tab" aria-selected={v.id === current.id}
              className={v.id === current.id ? 'on' : ''} onClick={() => setView(v.id)}>
              {v.label}
            </button>
          ))}
        </div>
      )}
      {current.id === 'heat' && <p className="hint">{t.heatHint}</p>}
      {current.id === 'mask' && <p className="hint">{t.maskHint}</p>}
    </div>
  )
}

function spokenSummary(r, t, lang, info) {
  if (r.status === 'not_sure') return `${t.sayNotSure} ${t[r.reason_code] || ''}`
  const crop = cropName(lang, r.crop)
  if (r.is_healthy) return t.sayHealthy(crop)
  const name = info?.name?.replace(/\s*\(.*\)$/, '') || r.disease
  let s = t.sayDisease(crop, name, Math.round(r.confidence * 100))
  if (r.severity) s += ' ' + t.saySeverity(Math.round(r.severity.percent), t[r.severity.level])
  const first = info?.organic?.[0] || info?.chemical?.[0]
  if (first) s += ` ${t.sayFirstStep} ${first}`
  return s
}

function SpeakButton({ text, lang, t }) {
  const [speaking, setSpeaking] = useState(false)
  const [noVoice, setNoVoice] = useState(false)
  const synth = window.speechSynthesis
  useEffect(() => () => synth?.cancel(), [synth])
  useEffect(() => { setNoVoice(false); setSpeaking(false); synth?.cancel() }, [text, synth])
  if (!synth) return null

  function speak() {
    if (speaking) { synth.cancel(); setSpeaking(false); return }
    const code = LANGS.find((l) => l.id === lang).speech
    const voices = synth.getVoices()
    const voice = voices.find((v) => v.lang.replace('_', '-') === code)
      || voices.find((v) => v.lang.toLowerCase().startsWith(lang))
    if (!voice && voices.length && lang !== 'en') setNoVoice(true)
    const u = new SpeechSynthesisUtterance(text)
    u.lang = code
    if (voice) u.voice = voice
    u.rate = 0.95
    u.onend = u.onerror = () => setSpeaking(false)
    setSpeaking(true)
    synth.speak(u)
  }

  return (
    <>
      <button className="speak" onClick={speak} aria-pressed={speaking}>
        <span aria-hidden="true">{speaking ? '■' : '🔊'}</span> {speaking ? t.stop : t.listen}
      </button>
      {noVoice && <p className="muted">{t.noVoice}</p>}
    </>
  )
}

function Result({ r, t, lang, tr }) {
  const info = tr?.[r.label]
  const disclaimer = tr?._meta?.disclaimer
  const speech = spokenSummary(r, t, lang, info)

  if (r.status === 'not_sure') {
    return (
      <section className="card banner warn">
        <div className="row"><strong>{t.notSure}</strong><SpeakButton text={speech} lang={lang} t={t} /></div>
        <p>{t[r.reason_code]}</p>
        {r.reason_code === 'low_confidence' && (
          <p className="muted">{t.bestGuess}: {info?.name || r.disease}, {pct(r.confidence)} {t.confidence.toLowerCase()}.</p>
        )}
      </section>
    )
  }

  const sev = r.severity
  return (
    <>
      <section className={`card banner ${r.is_healthy ? 'good' : 'bad'}`}>
        <div className="row">
          <span className="crop">{cropName(lang, r.crop)}</span>
          <SpeakButton text={speech} lang={lang} t={t} />
        </div>
        <h2>{r.is_healthy ? t.healthy : (info?.name?.replace(/\s*\(.*\)$/, '') || r.disease)}</h2>
        {info?.cause && <p className="cause">{info.cause}</p>}
        <div className="meter" aria-label={`${t.confidence} ${pct(r.confidence)}`}>
          <div style={{ width: pct(r.confidence) }} />
        </div>
        <p className="muted">{t.confidence} {pct(r.confidence)}</p>
      </section>

      {r.offline && <p className="offline-note">{DEMO ? t.demoResult : NO_SERVER ? t.noServerResult : t.offlineResult}</p>}

      {sev && !r.is_healthy && (
        <section className="card">
          <h3>{t.howBad}</h3>
          <div className={`sev sev-${sev.level}`}>
            <span className="sev-num">{Math.round(sev.percent)}%</span>
            <span>{t.ofLeaf} · <strong>{t[sev.level]}</strong></span>
          </div>
          <div className="sev-scale">
            <span className={sev.level === 'mild' ? 'on' : ''}>{t.mild} &lt;10%</span>
            <span className={sev.level === 'moderate' ? 'on' : ''}>{t.moderate} 10–30%</span>
            <span className={sev.level === 'severe' ? 'on' : ''}>{t.severe} &gt;30%</span>
          </div>
        </section>
      )}

      {info && (
        <section className="card">
          {info.symptoms && !r.is_healthy && <Block title={t.signs}>{info.symptoms}</Block>}
          {info.spread && <Block title={t.spread}>{info.spread}</Block>}
          <List title={t.organic} items={info.organic} />
          <List title={t.chemical} items={info.chemical} />
          <List title={r.is_healthy ? t.keepHealthy : t.prevention} items={info.prevention} />
          {disclaimer && <p className="disclaimer">{disclaimer}</p>}
        </section>
      )}

      {DEMO && <p className="offline-note">{t.chatDemo}</p>}
      {!NO_SERVER && <Chat r={r} t={t} lang={lang} />}

      <section className="card">
        <h3>{t.others}</h3>
        <ul className="top3">
          {r.top3.slice(1).map((x) => (
            <li key={x.label}>
              <span>{tr?.[x.label]?.name || `${x.disease} (${x.crop})`}</span><span>{pct(x.confidence)}</span>
            </li>
          ))}
        </ul>
      </section>
    </>
  )
}

function Block({ title, children }) {
  return (<div className="block"><h3>{title}</h3><p>{children}</p></div>)
}

function List({ title, items }) {
  if (!items?.length) return null
  return (
    <div className="block">
      <h3>{title}</h3>
      <ul>{items.map((x) => <li key={x}>{x}</li>)}</ul>
    </div>
  )
}
