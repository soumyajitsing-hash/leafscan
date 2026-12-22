// Step 13: follow-up questions about the diagnosis, answered by the server's
// /chat endpoint (Claude, grounded in the treatment guide).
import { useEffect, useRef, useState } from 'react'

export default function Chat({ r, t, lang }) {
  const [msgs, setMsgs] = useState([]) // [{role, content}]
  const [text, setText] = useState('')
  const [busy, setBusy] = useState(false)
  const [note, setNote] = useState('')
  const endRef = useRef(null)

  // a new scan starts a new conversation
  useEffect(() => { setMsgs([]); setNote('') }, [r])
  useEffect(() => { endRef.current?.scrollIntoView({ block: 'nearest' }) }, [msgs, busy])

  async function ask(q) {
    q = q.trim()
    if (!q || busy) return
    setText('')
    setNote('')
    const history = msgs
    setMsgs([...history, { role: 'user', content: q }])
    setBusy(true)
    try {
      const diagnosis = {
        label: r.label, confidence: r.confidence, status: r.status,
        severity: r.severity ? { percent: r.severity.percent, level: r.severity.level } : null,
      }
      let res
      try {
        res = await fetch('/chat', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ diagnosis, history, question: q, lang }),
        })
      } catch {
        throw new Error(t.chatOffline)
      }
      const data = await res.json().catch(() => ({}))
      if (res.status === 503) throw new Error(t.chatNotSetup)
      if (!res.ok) throw new Error(t.chatErr)
      const reply = data.refused ? t.chatRefused : data.answer
      setMsgs((m) => [...m, { role: 'assistant', content: reply }])
    } catch (err) {
      setMsgs(history) // drop the unanswered question; keep it in the box to retry
      setText(q)
      setNote(err.message || t.chatErr)
    } finally {
      setBusy(false)
    }
  }

  return (
    <section className="card chat">
      <h3>{t.askTitle}</h3>
      <p className="muted">{t.askHint}</p>

      {msgs.length > 0 && (
        <div className="msgs" aria-live="polite">
          {msgs.map((m, i) => (
            <div key={i} className={`msg ${m.role}`}>{m.content}</div>
          ))}
          {busy && <div className="msg assistant typing">{t.thinking}</div>}
          <div ref={endRef} />
        </div>
      )}

      {msgs.length === 0 && (
        <div className="chips">
          {t.suggest.map((s) => (
            <button key={s} onClick={() => ask(s)} disabled={busy}>{s}</button>
          ))}
        </div>
      )}

      {note && <p className="chat-note">{note}</p>}

      <form className="ask" onSubmit={(e) => { e.preventDefault(); ask(text) }}>
        <input value={text} onChange={(e) => setText(e.target.value)} placeholder={t.askPlaceholder}
          maxLength={1000} aria-label={t.askPlaceholder} disabled={busy} />
        <button type="submit" disabled={busy || !text.trim()}>{t.send}</button>
      </form>
      <p className="muted small">{t.aiNote}</p>
    </section>
  )
}
