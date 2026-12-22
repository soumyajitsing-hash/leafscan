# Decision Log

> One entry per decision. Never delete one. If a decision changes, add a new entry and mark the old one **Superseded by D-xxx**.
> ✅ Decided · ⚠️ Assumed (needs team confirmation) · 🟡 Open · ♻️ Superseded

## Summary
| ID | Decision | Status |
|---|---|---|
| D-001 | Topic: AI-powered plant disease detection | ✅ |
| D-002 | Platform: PWA (web, mobile-first) | ✅ |
| D-003 | Go beyond the basic version with standout features | ✅ |
| D-004 | Datasets: PlantVillage + own field images | ✅ |
| D-005 | Compare MobileNetV3, EfficientNet and ResNet → keep MobileNetV3 | ✅ |
| D-006 | Stack: Python, TensorFlow, FastAPI, React | ✅ |
| D-007 | Chatbot uses RAG, not a plain LLM | ✅ |
| D-008 | Report written as a plan/design report (no results claimed) | ✅ |
| D-009 | Crops: tomato, potato, rice, chilli | ♻️ Superseded by D-017 |
| D-010 | Team size: 4 | ⚠️ |
| D-011 | Timeline runs to May 2027 (8th semester) | ♻️ Superseded by D-016 |
| D-012 | Regional language: Bengali (plus Hindi) | ✅ |
| D-013 | Chatbot vs offline mode first (if time is short) | 🟡 |
| D-014 | Chatbot model: Claude Opus 5.5 via the Claude API | ✅ |
| D-015 | Hosting for the demo | 🟡 |
| D-016 | Build now, step by step; not tied to the college timeline | ✅ |
| D-017 | Start with tomato + potato (13 classes) | ✅ |
| D-018 | Train a head on a frozen backbone (CPU-friendly) | ✅ |
| D-019 | "Not sure" rules: confidence < 60% or < 10% plant-coloured area | ✅ |
| D-020 | Severity = colour-based lesion share of the leaf | ✅ |
| D-021 | App name "LeafScan"; one server serves API + web app | ✅ |
| D-022 | Offline: full-precision ONNX model in the browser | ✅ |
| D-023 | Voice: phone's built-in text-to-speech | ✅ |
| D-024 | Chatbot key lives on the machine that runs the server | ✅ |
| D-025 | Field study design: expert labels, split by site, PlantDoc as baseline | ✅ |
| D-026 | App uses the field-trained model (`mobilenetv3_field`) | ✅ |

---

## D-001 — Topic
- **Decision:** AI-Powered Plant Disease Detection System
- **Why:** Practical, solves a real problem (up to 40% crop loss), plenty of data. Risk: very common topic → handled by D-003.

## D-002 — Platform: PWA
- **Options:** Website · native app (Flutter / React Native) · PWA
- **Decision:** PWA
- **Why:** One codebase. Demos easily on a laptop and installs on a phone like an app with no Play Store. Less work than a native app, and still mobile-first for farmers in the field.
- **If changed:** switching to Flutter needs only small edits to report Ch. 3 and the tech table.

## D-003 — Standout features
- **Decision:** Core = detection + confidence, "not sure" handling, Grad-CAM, severity, treatment advice. Standout = regional language + voice, offline mode, RAG chatbot. Optional = weather alerts, history, case map.
- **Why:** Examiners have seen "photo in → disease name out" many times. Explainability, severity and local-language support make the project stand out.

## D-004 — Datasets
- **Decision:** PlantVillage, plus 300–500 of our own field photos from local farms or a nursery
- **Why:** PlantVillage photos are lab images on plain backgrounds, and models trained on them do badly in the field. Showing the lab-vs-field accuracy gap is our strongest research point.

## D-005 — Model comparison
- **Decision:** Compare MobileNetV3, EfficientNet and ResNet on accuracy, size and speed, then choose one. Report precision, recall, F1 and a confusion matrix. Target ≥ 90% accuracy.
- **Why:** A justified choice makes the technical side solid for the viva. A light model is needed for offline mode.
- **Result (same 1,071-image test set, frozen backbone):**

  | Model | Test accuracy | Macro F1 | Size | CPU time / image* |
  |---|---|---|---|---|
  | ResNet50 | 95.0% | 0.950 | 95.1 MB | ~305 ms |
  | MobileNetV3-Large | 94.2% | 0.944 | 12.7 MB | ~185 ms |
  | EfficientNet-B0 | 93.9% | 0.941 | 17.1 MB | ~320 ms |

  *measured while other jobs were running; compare roughly.
- **Decision:** Keep **MobileNetV3** in the app. ResNet50 is only 0.8 points better but 7.5× larger, too big for offline use on a phone.

## D-006 — Tech stack
- **Decision:** Python + TensorFlow (TFLite/ONNX for offline), FastAPI backend, React frontend (PWA)
- **Why:** As written in report Ch. 3. TensorFlow exports easily to mobile.

## D-007 — Chatbot design
- **Decision:** LLM + RAG over a small disease and treatment knowledge base (ICAR / KVK sources)
- **Why:** Keeps answers grounded instead of made up. Treatment advice carries a "confirm with a local agri officer" note.

## D-008 — Report style
- **Decision:** Plan/design report with no results claimed. First working model to be shown at the 18–20 Jan presentation.
- **Why:** The project isn't built yet. Add real progress if any exists before printing.

## D-009 — Crops ⚠️
- **Assumed in report:** tomato, potato, rice, chilli
- **To confirm:** do these suit local farms we can photograph?

## D-010 — Team size ⚠️
- **Assumed in report:** 4 members (Table 5.2)

## D-011 — Timeline ♻️ Superseded by D-016
- **Assumed in report:** 8th semester dates, running to May 2027

## D-012 — Regional language ✅
- **Options:** Bengali (college is in West Bengal), others
- **Decision:** Bengali, plus Hindi and English. The interface and all treatment text are translated.
- **Why:** The local language for farmers near the college. **A native speaker on the team should review the Hindi and Bengali text.**

## D-013 — Priority if time is short 🟡
- **Advice:** Core + Grad-CAM + treatment + language + **either** the chatbot **or** offline mode is already well above average.
- **Decision:**

## D-014 — LLM for the chatbot ✅
- **Decision:** Claude Opus 5.5 (`claude-opus-5-5`) through the Claude API, with low effort for quick chat answers, prompt caching, and automatic fallback to another model if a request is declined. The model can be changed with the `CHAT_MODEL` environment variable (e.g. `claude-haiku-5-5` costs much less per answer).
- **How it stays grounded:** for each question the server retrieves the knowledge-base entry for the diagnosed disease (in English and the chosen language), plus any other disease the question names, and Claude is told to answer only from that, never give doses, and say when the guide doesn't cover something.
- **Why:** Good Hindi/Bengali answers; grounding keeps answers tied to our checked treatment text.

## D-015 — Demo hosting 🟡
- **Options:** run locally · Render · Hugging Face Spaces · Vercel (frontend)
- **Decision:**

## D-016 — Build now
- **Date:** 2026-12-20
- **Decision:** Start building immediately, following the step order in `plan.md` §5. The college timeline (May 2027) does not drive the plan.
- **Why:** The team wants the working system now, not spread over the semester.
- **Note:** The printed report still has its own timeline (Ch. 5). That is fine, since the report is a separate document.

## D-017 — Crops: tomato + potato first
- **Date:** 2026-12-20
- **Decision:** 13 classes: tomato (10 incl. healthy) and potato (3 incl. healthy), from PlantVillage. Up to 600 images per class: 4,987 train / 1,067 val / 1,071 test.
- **Why:** PlantVillage has no rice or chilli images, and capping per class keeps CPU training fast. Rice/chilli need another dataset or our own photos later.

## D-018 — Training method
- **Decision:** ImageNet-pretrained backbone, frozen. Features are computed once (plus one augmented copy of the training set), and only the classifier head is trained.
- **Why:** No GPU in the build environment. Gave 94.2% test accuracy with MobileNetV3. Fine-tuning the backbone (e.g. on Colab GPU) can raise it later.

## D-019 — "Not sure" rules
- **Decision:** Say "not sure" if confidence < 60%, or if under 10% of the (blurred) image is plant-coloured.
- **Why:** Rejects plain/non-plant images and random noise while rejecting < 1% of real test leaves. Limitation: a non-leaf green photo (e.g. grass) can still pass.

## D-020 — Severity method
- **Decision:** Leaf mask from colour (holes filled, largest region, edges skipped). Lesion = leaf pixels that are not healthy green. Mild < 10%, moderate 10–30%, severe > 30%.
- **Why:** Simple, explainable and needs no labelled masks. Works best with one leaf on a plain background.

## D-021 — App name and serving
- **Decision:** App called **LeafScan**. FastAPI serves both `/predict` and the built React PWA, so the demo is one command.
- **Why:** Simplest to run and demo.

## D-022 — Offline model format
- **Decision:** Export the Keras model to ONNX (12 MB) and run it in the browser with ONNX Runtime Web. The service worker caches the app, the model and the treatment text on first visit.
- **Why:** The 8-bit version was only 3.3 MB but accuracy fell from 94.3% to 79.9%, so we kept full precision. Offline mode gives the diagnosis, confidence, "not sure" check and treatment. The heatmap and severity still need the server.

## D-023 — Voice output
- **Decision:** Use the browser's built-in speech (Web Speech API) to read a short summary: crop, disease, confidence, severity and the first treatment step.
- **Why:** Free, works offline, no API key. Hindi/Bengali voices depend on the phone (most Android phones have them through Google text-to-speech). The app shows a message if the voice is missing.

## D-024 — Where the chatbot key lives
- **Decision:** The Anthropic API key is set on the computer that runs the server (`ANTHROPIC_API_KEY`, or `ant auth login`). It is never put in the code, the repo or the web app.
- **Why:** Claude Code cloud sessions can't store a Claude API key as a protected secret, so the chatbot is run for real on a team laptop. Without a key, the rest of the app works and the chat box says the assistant isn't set up.

## D-025 — Field study design
- **Date:** 2026-12-20
- **Decision:** Collect 300–600 local photos with labels verified by an expert (KVK / agri officer / faculty), split train/test **by site**, and use PlantDoc (public field photos, CC BY 4.0) as a baseline and extra training data. Full plan: `docs/field_study.md`.
- **Why:** The lab model scored 94.2% on lab photos but only 20.0% on PlantDoc field photos. Adding ~870 PlantDoc photos to training raised field accuracy to 35.3% on 85 held-out field photos (lab: 91.6%).

## D-026 — Which model the app uses ✅
- **Options:** (a) keep the lab model (`mobilenetv3`: best lab score), (b) switch to `mobilenetv3_field` (trained with PlantDoc: better on real photos, holds back unclear photos more often, lab 91.6%), (c) wait for the model trained with our own photos.
- **Suggested:** (b) for now, then (c). Real users send field photos.
- **Date:** 2026-12-20
- **Decision:** (b). The server and the offline model now use `mobilenetv3_field` by default.
- **Trade-off we accept:** lab accuracy 94.2% → 91.6%, for field accuracy 22% → 35% and far fewer confident wrong answers on real photos.
- **To go back:** start the server with `MODEL_ARCH=mobilenetv3` and run `python ml/export_web.py --arch mobilenetv3`.
- **Next:** replace it with a model trained on our own photos once the field study is done (option c).

---

<!-- Template
## D-xxx — Title
- **Status / Date:**
- **Options:**
- **Decision:**
- **Why:**
- **Decided by:**
-->
