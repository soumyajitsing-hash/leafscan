"""Step 13: AI assistant for follow-up questions after a diagnosis.

Grounded answers (retrieval-augmented):
  1. Retrieve: the knowledge-base entry for the diagnosed disease (in the
     user's language and in English), plus any other entries the question
     mentions (e.g. "is this like late blight?").
  2. Generate: Claude answers using only that material, in the user's
     language, and says when the knowledge base doesn't cover something.

Needs an Anthropic API key in the ANTHROPIC_API_KEY environment variable
(or an `ant auth login` profile). Without one, /chat returns a clear
"not configured" message and the rest of the app works as before.
"""
import json
import os
import re
from pathlib import Path

import anthropic

DATA = Path(__file__).parent / "data"
LANG_NAMES = {"en": "English", "hi": "Hindi", "bn": "Bengali"}
MODEL = os.environ.get("CHAT_MODEL", "claude-opus-5-5")
MAX_HISTORY = 12      # earlier turns kept per request
MAX_QUESTION = 1000   # characters

KB = {
    "en": json.loads((DATA / "treatments.json").read_text()),
    "hi": json.loads((DATA / "treatments.hi.json").read_text()),
    "bn": json.loads((DATA / "treatments.bn.json").read_text()),
}

# Stable instructions (kept identical between requests so they can be cached).
SYSTEM = """You are LeafScan's crop-health assistant. You help farmers and gardeners in India \
after the LeafScan app has diagnosed a tomato or potato leaf from a photo.

How to answer:
- Base every answer on the KNOWLEDGE provided in the conversation. It comes from the app's \
treatment guide. You may add widely accepted, low-risk good practice (hygiene, spacing, \
watering, field scouting) but never invent products, doses, mixing ratios or spray schedules.
- If the knowledge does not cover the question, say so plainly and suggest asking the local \
Krishi Vigyan Kendra (KVK) or agriculture officer.
- For any chemical, never give a dose. Say to follow the product label and confirm with the \
KVK or agriculture officer, and mention protective gear and the waiting period before harvest.
- The diagnosis comes from an AI model and can be wrong. If the farmer describes symptoms that \
don't match it, say so and suggest a clearer photo or an expert check.
- Only discuss plant health, farming and this diagnosis. Politely decline anything else.
- Reply in the language the user asks for. Keep chemical and scientific names in English \
letters. Use short sentences and simple words a farmer would use. Keep answers under about \
150 words unless the user asks for more detail. Plain text with short lists is fine; no tables."""


def _entry_text(label, lang):
    e = KB[lang].get(label)
    if not e:
        return ""
    parts = [f"Disease: {e['name']}"]
    for key, title in (("cause", "Cause"), ("symptoms", "Signs"), ("spread", "How it spreads")):
        if e.get(key):
            parts.append(f"{title}: {e[key]}")
    for key, title in (("organic", "Organic control"), ("chemical", "Chemical control"),
                       ("prevention", "Prevention")):
        if e.get(key):
            parts.append(f"{title}:\n" + "\n".join(f"- {x}" for x in e[key]))
    return "\n".join(parts)


def retrieve(label, question, lang):
    """Return the knowledge text for this question."""
    labels = [label] if label in KB["en"] else []
    # other entries the question names, matched on English or local names
    q = question.lower()
    for other in KB["en"]:
        if other.startswith("_") or other in labels:
            continue
        names = {KB[l][other]["name"].split("(")[0].strip().lower() for l in KB if other in KB[l]}
        names.add(other.split("___")[1].replace("_", " ").lower())
        if any(n and n in q for n in names):
            labels.append(other)
    blocks = []
    for lab in labels[:3]:
        text = _entry_text(lab, "en")
        if lang != "en":
            text += f"\n\n(Same entry in {LANG_NAMES[lang]}:)\n" + _entry_text(lab, lang)
        blocks.append(text)
    blocks.append("General note: " + KB["en"]["_meta"]["disclaimer"])
    return "\n\n---\n\n".join(blocks)


class NotConfigured(Exception):
    pass


_client = None


def client():
    global _client
    if _client is None:
        try:
            _client = anthropic.Anthropic()
        except anthropic.AnthropicError as e:  # no credentials found
            raise NotConfigured(str(e))
    return _client


def build_messages(diagnosis, history, question, lang):
    """Conversation for the API: one context turn, earlier chat, the new question."""
    label = diagnosis.get("label", "")
    crop, _, disease = label.partition("___")
    sev = diagnosis.get("severity") or {}
    facts = [f"Crop: {crop or 'unknown'}",
             f"Diagnosis: {disease.replace('_', ' ') or 'unknown'}",
             f"Model confidence: {round(100 * float(diagnosis.get('confidence', 0)))}%"]
    if sev.get("percent") is not None and sev.get("level") not in (None, "none"):
        facts.append(f"Estimated leaf area affected: {round(sev['percent'])}% ({sev['level']})")
    if diagnosis.get("status") == "not_sure":
        facts.append("The app was NOT sure about this diagnosis.")

    context = ("LEAF SCAN RESULT\n" + "\n".join(facts) +
               "\n\nKNOWLEDGE\n" + retrieve(label, question, lang))
    msgs = [
        {"role": "user", "content": context},
        {"role": "assistant", "content": "Understood. I'll answer using this scan result and knowledge."},
    ]
    for m in history[-MAX_HISTORY:]:
        if m.get("role") in ("user", "assistant") and isinstance(m.get("content"), str) and m["content"].strip():
            msgs.append({"role": m["role"], "content": m["content"][:4000]})
    # the API needs user/assistant turns to alternate
    if msgs[-1]["role"] == "user":
        msgs.append({"role": "assistant", "content": "…"})
    msgs.append({"role": "user",
                 "content": f"{question}\n\n(Answer in {LANG_NAMES.get(lang, 'English')}.)"})
    return msgs


def answer(diagnosis, history, question, lang="en"):
    question = (question or "").strip()[:MAX_QUESTION]
    if not question:
        raise ValueError("Empty question.")
    lang = lang if lang in LANG_NAMES else "en"
    try:
        response = _create(diagnosis, history, question, lang)
    except TypeError as e:  # the SDK found no API key or sign-in
        if "authentication" in str(e).lower():
            raise NotConfigured(str(e))
        raise
    if response.stop_reason == "refusal":
        return {"answer": None, "refused": True}
    text = "".join(b.text for b in response.content if b.type == "text").strip()
    return {"answer": text, "refused": False, "model": response.model}


def _create(diagnosis, history, question, lang):
    return client().beta.messages.create(
        model=MODEL,
        max_tokens=16000,
        system=SYSTEM,
        messages=build_messages(diagnosis, history, question, lang),
        output_config={"effort": "low"},            # quick chat answers
        cache_control={"type": "ephemeral"},         # reuse the stable prefix across turns
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",                         # retry on another model if one declines
    )
