"""FastAPI backend.

Run:  .venv/bin/uvicorn backend.app:app --port 8000
Open: http://localhost:8000  (web app, after `npm run build` in frontend/)
API:  POST an image to /predict  (form field "file")
      POST /chat     (JSON: diagnosis, history, question, lang) - needs ANTHROPIC_API_KEY
      GET  /health
"""
import json
import os
from pathlib import Path

import anthropic
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from backend import chatbot, severity
from backend.inference import Predictor, load_image, to_array

MODEL_ARCH = os.environ.get("MODEL_ARCH", "mobilenetv3_field")  # decision D-026
MAX_BYTES = 10 * 1024 * 1024

app = FastAPI(title="Plant Disease Detection API", version="0.1")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"],
                   allow_headers=["*"])
predictor = Predictor(MODEL_ARCH)
TREATMENTS = json.loads(
    (Path(__file__).parent / "data" / "treatments.json").read_text())


@app.get("/health")
def health():
    return {"status": "ok", "model": predictor.metrics,
            "classes": predictor.classes}


@app.post("/predict")
async def predict(file: UploadFile = File(...)):
    data = await file.read()
    if not data:
        raise HTTPException(400, "Empty file.")
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "Image is larger than 10 MB.")
    try:
        img = load_image(data)
    except Exception:
        raise HTTPException(400, "Could not read the image. Use JPG or PNG.")
    result = predictor.predict(img)
    result.pop("_cam", None)
    if result["status"] == "ok":
        result["severity"] = severity.estimate(to_array(img), result["is_healthy"])
        result["treatment"] = TREATMENTS.get(result["label"])
    else:
        result["severity"] = None
        result["treatment"] = None
    result["disclaimer"] = TREATMENTS["_meta"]["disclaimer"]
    return result


class ChatRequest(BaseModel):
    diagnosis: dict = Field(default_factory=dict)  # the /predict result (label, confidence, severity...)
    history: list[dict] = Field(default_factory=list)  # [{role: user|assistant, content: str}]
    question: str
    lang: str = "en"


NOT_CONFIGURED = ("The assistant is not set up on this server. Set the ANTHROPIC_API_KEY "
                  "environment variable and restart the server.")


@app.post("/chat")
async def chat(req: ChatRequest):
    try:
        return await run_in_threadpool(
            chatbot.answer, req.diagnosis, req.history, req.question, req.lang)
    except ValueError as e:
        raise HTTPException(400, str(e))
    except (chatbot.NotConfigured, anthropic.AuthenticationError):
        raise HTTPException(503, NOT_CONFIGURED)
    except anthropic.RateLimitError:
        raise HTTPException(429, "The assistant is busy. Please try again in a minute.")
    except anthropic.APIConnectionError:
        raise HTTPException(502, "Could not reach the AI service. Check the internet connection.")
    except anthropic.APIStatusError as e:
        raise HTTPException(502, f"The AI service returned an error ({e.status_code}).")
    except anthropic.AnthropicError as e:  # e.g. no credentials could be resolved
        if "auth" in str(e).lower() or "api_key" in str(e).lower():
            raise HTTPException(503, NOT_CONFIGURED)
        raise HTTPException(502, "The assistant failed. Please try again.")


@app.get("/treatments")
def treatments():
    return TREATMENTS


# Serve the built web app (frontend/dist) from the same server, if it exists.
_DIST = Path(__file__).resolve().parent.parent / "frontend" / "dist"
if _DIST.exists():
    from fastapi.staticfiles import StaticFiles
    app.mount("/", StaticFiles(directory=_DIST, html=True), name="web")
