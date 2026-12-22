# Project Plan — AI-Powered Plant Disease Detection System

> Team final year project · BTech CSBS, 7th semester · 6 credits
> Source: the planning chat with Claude and the 28-page project report (college format).
> **Build mode: now.** This plan is for building the system right away, step by step. It does not follow the college timeline.
> Items marked ⚠️ were **assumed in the report**. The team still needs to confirm them.

## 1. What the project is (in one paragraph)
Farmers lose up to 40% of crops to pests and diseases each year. We are building a tool where a user takes a photo of a leaf. The tool finds the disease, shows *where* it is on the leaf, says *how bad* it is and suggests treatment. Results come in the user's own language, with voice, and the tool works even without internet. It is built as a **Progressive Web App (PWA)**: a website that opens on a laptop for the demo and installs on a phone like an app.

## 3. Features
### Core (must have)
1. Disease detection from a leaf photo, with a **confidence score**
2. **"Not sure" handling**: warn when the image isn't a leaf or confidence is low, instead of guessing
3. **Grad-CAM heatmap** (Explainable AI) showing which part of the leaf the model used
4. **Severity estimation**, e.g. "~30% of leaf area affected", using simple segmentation
5. **Treatment recommendations**, organic and chemical, sourced from ICAR / KVK guides, with a note to confirm with a local agri officer

### Standout
6. **Regional language and voice output**: Hindi plus the regional language, with text-to-speech
7. **Offline mode**: a lightweight model (TFLite / ONNX) that runs on the phone
8. **AI assistant chatbot**: follow-up questions answered by an LLM with RAG over a disease and treatment knowledge base, so answers stay grounded

### Research point (most valued by examiners)
9. **Real-field images**: collect 300–500 photos from local farms or a nursery and compare accuracy on lab images vs field images

### Optional extras (only if time allows)
- Weather-based risk alerts (high humidity → higher fungal risk)
- Scan history per user
- Map of reported cases by area

## 4. Technical approach
| Area | Choice |
|---|---|
| Platform | PWA (web, mobile-first, installable) |
| Datasets | PlantVillage (lab) + own field photos (300–500); PlantDoc possible |
| Crops | **Tomato and potato** for now (13 classes). PlantVillage has no rice or chilli (see D-017) |
| Models compared | MobileNetV3, EfficientNet, ResNet → MobileNetV3; the app uses it trained with field photos (`mobilenetv3_field`, D-026) |
| Method | CNN with transfer learning |
| ML framework | Python + TensorFlow (TFLite export for offline) |
| Backend | FastAPI |
| Frontend | React (PWA) |
| Chatbot | LLM + RAG over a treatment knowledge base |
| Metrics | Accuracy, precision, recall, F1, confusion matrix. Target ≥ **90% accuracy** |

Architecture (report Ch. 3): phone/browser → FastAPI server (model + Grad-CAM + severity + chatbot) → database.

## 5. Build order (starting now)
Build in this order. Each step ends with something that runs. Move on only when its **Done when** check passes.

| # | Step | Done when | Status |
|---|---|---|---|
| 1 | Project setup: repo layout (`ml/`, `backend/`, `frontend/`), Python env, TensorFlow | `python -c "import tensorflow"` works | ✅ |
| 2 | Dataset: download PlantVillage (from GitHub); keep the chosen crops; train/val/test split | Split folders exist with image counts printed | ✅ |
| 3 | Baseline model: MobileNetV3 transfer learning | Test accuracy, precision, recall, F1 and confusion matrix saved | ✅ |
| 4 | Model comparison: EfficientNet and ResNet on the same split | Comparison table (accuracy, size, speed) | ✅ ResNet50 95.0%, MobileNetV3 94.2%, EfficientNet 93.9%; MobileNetV3 kept (D-005) |
| 5 | Backend: FastAPI `/predict` endpoint | Upload an image → JSON with disease + confidence | ✅ |
| 6 | "Not sure" handling: low-confidence / not-a-leaf check | Random non-leaf image returns "not sure" | ✅ |
| 7 | Grad-CAM heatmap | `/predict` also returns a heatmap overlay | ✅ |
| 8 | Severity estimation (leaf vs lesion segmentation) | Returns "% of leaf affected" | ✅ |
| 9 | Treatment info: JSON knowledge base (ICAR / KVK) | Each class shows organic + chemical options | ✅ |
| 10 | Frontend: React PWA (camera/upload → result page) | Works in the browser and installs on a phone | ✅ browser tested; phone install needs HTTPS hosting (not tested) |
| 11 | Language + voice: Hindi + regional, text-to-speech | Result page switches language and reads aloud | ✅ Hindi + Bengali; voice uses the phone's text-to-speech (not tested with real audio here) |
| 12 | Offline mode: TFLite / ONNX model in the browser | Prediction works with the network off | ✅ tested with network off; same answers as server on 13/13 classes |
| 13 | Chatbot: LLM + RAG over the treatment knowledge base | Follow-up questions answered from the sources | 🔄 built and tested with a mock; needs an API key to run for real (see README) |
| 14 | Field data study: test on our own field photos | Lab-vs-field accuracy table | 🔄 baseline done on PlantDoc (lab 94.2% → field 20.0%); own photos to collect, see `docs/field_study.md` |
| 15 | Extras (optional): weather alerts, scan history, case map | — | ⬜ |

**First demo milestone = steps 1–7 ✅ reached** (plus 8–10): detection + confidence + "not sure" + heatmap, from a web page or API.

### Build notes
- No GPU in this cloud session, so train on a **subset of crops** with a small, light model (MobileNetV3) first. Bigger runs can go on Google Colab later.
- Step 13 needs an LLM API key. Step 14 needs our own photos. Both depend on the team, so they come last.

## 6. Team & roles (fill in, also in report Table 5.2)
Report assumes **4 members** ⚠️.
| Member | Role |
|---|---|
| | ML model, datasets, Grad-CAM, severity |
| | Backend (FastAPI), chatbot / RAG |
| | Frontend (React PWA), language/voice, offline |
| | Report, field data collection, testing, slides |

## 7. Risks
- **Lab vs field gap:** PlantVillage-only models do badly on real photos → the field data study handles this.
- **Scope creep:** don't build everything at once. Core + Grad-CAM + treatment + language + (chatbot *or* offline) is already strong.
- **Too much at once:** get steps 1–7 working end to end before adding anything else.
