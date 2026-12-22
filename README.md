# LeafScan: AI-Powered Plant Disease Detection

A web app (PWA) that checks a photo of a tomato or potato leaf. It gives:
- the disease, with a confidence score
- a "not sure" warning for non-leaf or unclear photos
- a Grad-CAM heatmap showing where the model looked
- a severity estimate (% of the leaf affected: mild / moderate / severe)
- organic and chemical treatment advice, plus prevention
- English, Hindi and Bengali, with a "Listen" button that reads the result aloud
- offline mode: the model runs on the phone with no internet
- an AI assistant for follow-up questions, grounded in the treatment guide (needs an Anthropic API key)

Project tracking: [`plan.md`](plan.md) · [`updates.md`](updates.md) · [`decision.md`](decision.md)

## Results so far (PlantVillage test set, 1,071 images, 13 classes)
| Model | Test accuracy | Macro F1 | Size | CPU time / image |
|---|---|---|---|---|
| MobileNetV3-Large | 94.2% | 0.944 | 12.7 MB | ~185 ms |
| EfficientNet-B0 | 93.9% | 0.941 | 17.1 MB | ~320 ms |
| ResNet50 | 95.0% | 0.950 | 95.1 MB | ~305 ms |

The app uses MobileNetV3: ResNet50 is 0.8 points better but 7.5× larger (see decision D-005).

(CPU times were measured while other jobs ran, so compare them only roughly.)

**On real-field photos (PlantDoc), accuracy falls to 20%.** Training with field photos helps (35% on held-out field photos). See [`docs/field_study.md`](docs/field_study.md).

**The app uses `mobilenetv3_field`**: MobileNetV3 trained on PlantVillage plus PlantDoc field photos (lab test 91.6%, held-out field photos 35.3%). Decision D-026.

Details: `models/<model>/metrics.json`, `classification_report.txt`, `confusion_matrix.png`.

## Folder layout
```
ml/         data split, model code, training
backend/    FastAPI server: prediction, Grad-CAM, severity, treatments
frontend/   React PWA
models/     trained models and their metrics
data/       dataset (not in git; recreate with the steps below)
```

## Run it
Needs Python 3.11+ and Node 18+.

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

Get the data (tomato + potato from PlantVillage, ~360 MB) and split it:
```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/spMohanty/PlantVillage-Dataset.git data/pv
git -C data/pv sparse-checkout set --no-cone 'raw/color/Tomato*' 'raw/color/Potato*'
python3 ml/prepare_data.py
```

Train (skip: both trained models are included in `models/`):
```bash
.venv/bin/python ml/train.py --arch mobilenetv3                       # lab photos only
.venv/bin/python ml/train.py --arch mobilenetv3 --out mobilenetv3_field \
    --field-train data/plantdoc/train                                 # + field photos (app model)
```
(PlantDoc download: see `docs/field_study.md`.)

Export the model for offline use (skip: `frontend/public/model/model.onnx` is included; run this again and commit the
new file whenever you retrain the app model. It needs the dataset split from above):
```bash
.venv/bin/pip install onnx onnxruntime tf2onnx
.venv/bin/python ml/export_web.py
```

Build the web app and start the server:
```bash
cd frontend && npm install && npm run build && cd ..
.venv/bin/uvicorn backend.app:app --host 0.0.0.0 --port 8000
```
Open http://localhost:8000. On a phone on the same Wi-Fi, open `http://<laptop-ip>:8000`.
(Installing it as an app on the phone needs HTTPS, e.g. once it is hosted.)

## Put it online (Vercel)
Vercel hosts the web app only; the model runs in the browser. Import the repository, set **Root Directory** to
`frontend` and deploy (`frontend/vercel.json` holds the other settings). Camera, treatment advice, all three languages
and offline mode work. The heatmap, severity estimate and chatbot need the Python server, so they are left out.

## Chatbot (AI assistant)
The "Ask about this" box calls Claude through the server. Give the server credentials before starting it, either:

```bash
ant auth login   # or set ANTHROPIC_API_KEY
```

or set the key in the terminal that runs the server:

```bash
export ANTHROPIC_API_KEY=...   # from console.anthropic.com → API Keys
```

Then start the server as above. Never commit the key or put it in the web app.
Optional: `export CHAT_MODEL=claude-haiku-5-5` for a cheaper model (default: `claude-opus-5-5`).
Without credentials everything else works and the chat box says the assistant is not set up.
