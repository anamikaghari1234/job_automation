
import os
import json
import re
from pathlib import Path

import numpy as np
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from google import genai

load_dotenv()

# Gemini models
EMBED_MODEL = "gemini-embedding-001"

GEN_MODELS = [
    "gemini-3.5-flash-lite",
    "gemini-3.7-flash",
    "gemini-3.6-flash",
    "gemini-2.5-flash",
    "gemini-3.8-flash"
]

BASE = Path(__file__).resolve().parent.parent

api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    raise RuntimeError("GEMINI_API_KEY is missing from your .env file")

client = genai.Client(api_key=api_key)
app = FastAPI(title="Job Automation API")


# Request models
class ScoreReq(BaseModel):
    job_description: str
    profile_text: str | None = None


class LetterReq(BaseModel):
    title: str
    company: str
    job_description: str
    profile_text: str | None = None


class ExtractReq(BaseModel):
    resume_text: str


# Load user profile
def load_profile() -> str:
    return (BASE / "profile" / "profile.txt").read_text(
        encoding="utf-8"
    )


# Load prompt templates
def load_prompt(name: str) -> str:
    return (BASE / "prompts" / name).read_text(
        encoding="utf-8"
    )


# Clean job descriptions
def clean(text: str) -> str:
    text = re.sub(r"<[^>]+>", " ", text or "")
    return re.sub(r"\s+", " ", text).strip()


# Generate embeddings
def embed(text: str) -> np.ndarray:
    res = client.models.embed_content(
        model=EMBED_MODEL,
        contents=clean(text)[:8000]
    )
    return np.array(res.embeddings[0].values)


# Gemini generation with automatic model fallback
def generate(prompt: str) -> str:
    last_err = None

    for model in GEN_MODELS:
        try:
            res = client.models.generate_content(
                model=model,
                contents=prompt
            )

            if not res.text:
                raise ValueError("Gemini returned an empty response")

            return res.text.strip()

        except Exception as e:
            last_err = e
            print(f"{model} failed: {e}")
            continue

    raise HTTPException(
        status_code=502,
        detail=f"Gemini generation failed: {last_err}"
    )


# Health check
@app.get("/health")
def health():
    return {"status": "ok"}


# Job relevance scoring
@app.post("/score")
def score(req: ScoreReq):
    profile = req.profile_text or load_profile()

    a = embed(profile)
    b = embed(req.job_description)

    denominator = np.linalg.norm(a) * np.linalg.norm(b)

    if denominator == 0:
        raise HTTPException(
            status_code=500,
            detail="Unable to calculate similarity from empty embeddings"
        )

    cos = float(a @ b / denominator)

    # Scale cosine similarity to 0-100
    LOW, HIGH = 0.45, 0.85
    scaled = (cos - LOW) / (HIGH - LOW) * 100

    return {
        "score": round(max(0.0, min(100.0, scaled)), 1),
        "raw_cosine": round(cos, 4)
    }


# AI cover letter generation
@app.post("/cover-letter")
def cover_letter(req: LetterReq):
    prompt = load_prompt("cover_letter.txt").format(
        profile=req.profile_text or load_profile(),
        title=req.title,
        company=req.company,
        description=clean(req.job_description)[:6000],
    )

    return {"cover_letter": generate(prompt)}


# Resume profile extraction
@app.post("/extract-profile")
def extract_profile(req: ExtractReq):
    prompt = load_prompt("profile_extraction.txt").format(
        resume_text=req.resume_text[:8000]
    )

    raw = re.sub(
        r"^```json\s*|```$",
        "",
        generate(prompt),
        flags=re.M
    ).strip()

    try:
        return json.loads(raw)

    except json.JSONDecodeError:
        raise HTTPException(
            status_code=502,
            detail="Model did not return valid JSON"
        )
