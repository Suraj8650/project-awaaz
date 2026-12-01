import os
import logging
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from openai import OpenAI, APIError, AuthenticationError, RateLimitError



logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("awaaz")

APP_NAME = "Project Awaaz API"
MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
API_KEY = os.getenv("OPENAI_API_KEY")

app = FastAPI(title=APP_NAME, version="3.0.0", description="Project Awaaz assistant API")

origins = os.getenv("CORS_ORIGINS", "*").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in origins if origin.strip()],
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)

class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=12000)
    mode: Literal["personal", "business"] = "personal"

class ChatResponse(BaseModel):
    response: str
    model: str
    mode: str


def get_client() -> OpenAI:
    if not API_KEY:
        raise HTTPException(status_code=503, detail="OpenAI API key is not configured on the server.")
    return OpenAI(api_key=API_KEY, timeout=40.0, max_retries=1)



@app.get("/")
def root():
    return {"app": APP_NAME, "status": "running", "docs": "/docs", "health": "/health"}



@app.get("/health")
def health():
    return {"status": "ok", "api_configured": bool(API_KEY), "model": MODEL}



@app.post("/chat", response_model=ChatResponse)
def chat(payload: ChatRequest):
    client = get_client()
    mode_instructions = (
        "You are Awaaz, a thoughtful personal AI assistant. Help the user plan, understand, organize, and make decisions. Be clear, practical, and honest about limitations. Do not claim to have accessed live data, apps, or personal accounts unless a tool actually provided it."
        if payload.mode == "personal"
        else "You are Awaaz Business mode, an assistant for business planning, market thinking, strategy, operations, and idea development. Be practical and clear. Do not invent market research or claim to have accessed live data."
    )
    try:
        completion = client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content": mode_instructions},
                {"role": "user", "content": payload.message},
            ],
            temperature=0.7,
        )
        answer = completion.choices[0].message.content or "I couldn't generate a response. Please try again."
        return ChatResponse(response=answer, model=MODEL, mode=payload.mode)
    except AuthenticationError:
        logger.exception("OpenAI authentication failed")
        raise HTTPException(status_code=502, detail="The AI provider rejected the server API key. Check the OPENAI_API_KEY environment variable.")
    except RateLimitError:
        logger.exception("OpenAI rate limit or quota error")
        raise HTTPException(status_code=429, detail="The AI service is rate-limited or its API quota is exhausted. Please try later or check API billing.")
    except APIError as exc:
        logger.exception("OpenAI API error")
        raise HTTPException(status_code=502, detail="AI provider error. Please try again later.") from exc
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Unexpected chat error")
        raise HTTPException(status_code=500, detail="Unexpected server error. Please try again.") from exc
