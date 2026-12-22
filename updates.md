# Updates Log

> Newest entry on top. One entry per work session or team meeting.

---

## 2026-12-22 — Ready for Vercel
- **Done:** added `frontend/vercel.json` and a `NO_SERVER=1` build: the full installable app with the model in the browser. Camera, treatment advice, three languages and offline mode work.
- **Left out:** heatmap, severity estimate and chatbot (they need the Python server).
- **Setting to change on Vercel:** Root Directory = `frontend`.

---

## 2026-12-22 — This repo brought up to date with the full project
- **Problem:** this repo was made from an older copy of the project. It lacked the treatment files, `requirements.txt`, sample leaves, screenshots, the demo build and the latest app code, and the treatment files added on 2026-12-22 were rewritten drafts.
- **Done:** all project files now match the full project, including the original treatment files in English, Hindi and Bengali (the drafts are replaced).
- **Kept:** `frontend/public/model/model.onnx` stays in git, so offline mode works in a fresh clone. After retraining the app model, run `ml/export_web.py` and commit the new file, or phone and server will disagree.

---

## 2026-12-20 — Online demo page (no localhost needed)
- **Done:** `npm run build:demo` makes a server-free copy of the app in `frontend/dist-demo/`. The model runs in the browser; four sample leaves can be tried with one tap; uploads work; Hindi and Bengali work.
- **Left out of the demo:** heatmap, affected-area estimate and the AI assistant (they need the FastAPI server). The demo says so on screen.
- **Note:** the demo host does not serve `.onnx` files, so the demo build packs the same model as base64 in `model/model.json`. Same answers as the normal app on all four samples.
- Created as a private claude.ai page, "LeafScan demo".

---

## 2026-12-20 — App switched to the field-trained model
- **Done:** server and offline model now use `mobilenetv3_field` (D-026). Re-exported for offline use, rebuilt, retested: phone and server agree on the 13 test leaves; offline mode still works.
- **Note:** on lab photos it is a bit less sure of itself (more "not sure" answers); that is expected.
- **Next:** field photo collection (docs/field_study.md).

---

## 2026-12-20 — Step 14: field study planned, baseline measured
- **Done:**
  - Tested the model on PlantDoc's real-field photos (968 photos, 11 classes): **20.0% accuracy** (lab: 94.2%). The "not sure" check only held back 18%. **The app is not reliable on real farm photos yet.**
  - Trained a version with ~870 PlantDoc field photos added: field accuracy 22.4% → **35.3%** on 85 held-out field photos, right 53.8% of the time when it answers (was 22.5%), lab 91.6%.
  - Wrote `ml/eval_field.py` (field evaluation) and added `--field-train` to `ml/train.py`.
  - Wrote the study plan: `docs/field_study.md` (what to collect, photo rules, expert labels, consent, split by site, experiments E1–E7, report contents).
- **Next:** mentor → expert contact and farm visits; collect photos; decide D-026 (which model the app uses).
- **Blockers:** needs an expert to verify labels.

---

## 2026-12-20 — Step 13 chatbot built; model comparison done
- **Done:**
  - Model comparison finished: ResNet50 95.0%, MobileNetV3 94.2%, EfficientNet-B0 93.9%. Kept MobileNetV3 (7.5× smaller than ResNet50, needed for offline).
  - Chatbot: `POST /chat` on the server + "Ask about this" box on the result page, in all three languages, with suggested questions. Answers are grounded in the treatment guide (D-014).
  - Tested: the request is built correctly (checked against a local mock API) and the app shows a clear message when no key is set.
- **Not done:** no real answers yet. A Claude API key can't be stored in the cloud session, so the chatbot must be run on a laptop with the key set (README → Chatbot).
- **Next:** set the key on a team laptop and try real questions in all three languages; step 14 field photos.

---

## 2026-12-20 — Steps 11–12: languages, voice, offline
- **Done:**
  - Hindi and Bengali: whole interface plus all 13 treatment entries. Language switch in the header, remembered on the phone.
  - "Listen" button reads the result aloud in the chosen language.
  - Offline mode: the model (ONNX, 12 MB) runs in the browser. It was tested with the network off and gives the same answers as the server on one test leaf per class (13/13). "Auto" mode uses the server and falls back to the phone; "On this device" always uses the phone.
  - Model comparison: EfficientNet-B0 93.9% (MobileNetV3 94.2%). ResNet50 still training.
  - Fixed: training ran out of memory, so it now caches pooled features.
- **Next:** ResNet50 result → comparison table; step 13 chatbot (needs an LLM API key); step 14 field photos.
- **To check:** a native speaker should review the Hindi/Bengali text; test voice and "install app" on a real phone.

---

## 2026-12-20 — First working system (steps 1–10)
- **Done:**
  - Data: tomato + potato from PlantVillage, 13 classes, 7,125 images split 70/15/15.
  - Model: MobileNetV3 → **94.2% test accuracy**, macro F1 0.944, 12.7 MB.
  - Backend (FastAPI): `/predict` gives disease, confidence, top 3, "not sure" check, Grad-CAM heatmap, severity % and treatment advice for all 13 classes.
  - Web app (React PWA, "LeafScan"): take photo / upload, result page with heatmap and affected-area views, severity, treatment, disclaimer. Tested on a phone-sized screen.
- **In progress:** EfficientNet and ResNet50 training for the comparison (step 4).
- **Next:** Step 11 (Hindi + Bengali + voice), step 12 (offline), step 13 (chatbot needs an LLM API key).
- **Known limits:** trained on lab photos only; leaf check is colour-based; treatment text still needs checking against a specific ICAR/KVK source.

---

## 2026-12-20 — Switched to build-now plan
- **Done:** Replaced the semester timeline (to May 2027) with a 15-step build order to start immediately (`plan.md` §5, decision D-016).
- **Next:** Step 1, project setup.
- **Blockers:** none.

---

## 2026-12-20 — Report done, tracking docs set up
- **Done:**
  - Confirmed the topic is solid, *if* it goes beyond the basic "CNN on PlantVillage" version.
  - Chose the platform: **PWA** (web, installable on phone).
  - Final feature list agreed (see `plan.md` §3).
  - **Project report written** in the college's format: 28 pages, Word (`Project Report - AI Plant Disease Detection.docx`), plus an online proposal version on claude.ai.
    - Cover, certificate, declaration and approval pages follow the format exactly.
    - Abstract is 183 words (limit 200). Includes contents, lists of figures, tables and acronyms, an introduction, Ch. 1–5, a conclusion with a PO1–PO12 table, 9 references and 3 diagrams.
    - Written as a **plan/design report**. It claims no results yet.
  - Created `plan.md`, `updates.md` and `decision.md`.
- **Next (before 22 Dec):**
  - [ ] Fill placeholders: names, MAKAUT roll and registration numbers, guide's name (cover, certificate, approval, acknowledgement), member names in Table 5.2
  - [ ] Confirm the assumptions: 4 members; crops tomato/potato/rice/chilli; 8th-semester dates
  - [ ] If the title changes from "AI-Powered Plant Disease Detection System", change it on every page
  - [ ] Add any real progress (e.g. a trained model) if there is some
  - [ ] Recheck the contents page numbers after edits, then print
- **Next (after submission):** start the dataset and baseline model for the 18–20 Jan demo.
- **Blockers:** none.

---

<!-- Template
## YYYY-MM-DD — short title
- **Who:**
- **Done:**
- **Next:**
- **Blockers:**
-->
