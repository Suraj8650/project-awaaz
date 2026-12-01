
import os
import logging
from datetime import datetime
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from openai import OpenAI

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("awaaz")

APP_NAME = "Project Awaaz"
MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
API_KEY = os.getenv("OPENAI_API_KEY")

app = FastAPI(
    title="Project Awaaz API",
    version="4.0.0",
    description="Personal and Business AI Workspace"
)

origins = os.getenv("CORS_ORIGINS", "*").split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in origins],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

client = OpenAI(api_key=API_KEY) if API_KEY else None


# -------------------------
# DATA MODELS
# -------------------------

class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=12000)
    mode: Literal["personal", "business"] = "personal"


class ChatResponse(BaseModel):
    response: str
    model: str
    mode: str


class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    priority: Literal["low", "medium", "high"] = "medium"


# Temporary storage (resets when server restarts)
tasks = []
task_counter = 1


# -------------------------
# AI ENGINE
# -------------------------

def ask_ai(message: str, mode: str = "personal") -> str:
    if not client:
        raise HTTPException(
            status_code=503,
            detail="AI is not configured. Set OPENAI_API_KEY in Render."
        )

    if mode == "business":
        system_prompt = """
You are Awaaz Business Intelligence Assistant.
Help with business planning, productivity, customer communication,
strategy, decision-making, operations and ideas.

Be practical, structured, honest and clear.
Never invent market data, customers, sales figures or live information.
"""
    else:
        system_prompt = """
You are Awaaz Personal Intelligence Assistant.
Help the user plan their day, organize priorities,
understand information, manage tasks and make thoughtful decisions.

Be proactive in suggesting useful next steps.
Do not claim access to personal apps, messages, location,
calendar or live information unless it is explicitly provided.
"""

    try:
        result = client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": message}
            ],
            timeout=40
        )
        return result.choices[0].message.content or "I couldn't generate a response."

    except Exception as exc:
        logger.exception("AI request failed")
        raise HTTPException(
            status_code=502,
            detail="Awaaz AI could not complete the request."
        )


# -------------------------
# STATUS
# -------------------------

@app.get("/")
def home():
    return {
        "app": APP_NAME,
        "version": "4.0.0",
        "message": "Awaaz intelligence engine is running."
    }


@app.get("/health")
def health():
    return {
        "status": "ok",
        "api_configured": bool(API_KEY),
        "model": MODEL,
        "timestamp": datetime.utcnow().isoformat()
    }


# -------------------------
# CHAT
# -------------------------

@app.post("/chat", response_model=ChatResponse)
def chat(data: ChatRequest):
    response = ask_ai(data.message, data.mode)

    return ChatResponse(
        response=response,
        model=MODEL,
        mode=data.mode
    )


# -------------------------
# DAILY BRIEFING
# -------------------------

@app.get("/briefing")
def daily_briefing():
    today = datetime.now().strftime("%A, %d %B %Y")

    completed = sum(1 for t in tasks if t["completed"])
    pending = sum(1 for t in tasks if not t["completed"])

    prompt = f"""
Create a useful daily briefing for today: {today}.

My current tasks:
{tasks}

Completed tasks: {completed}
Pending tasks: {pending}

Give me:
1. A short opening summary
2. Three priorities for today
3. A practical time-management suggestion
4. One thing I should avoid wasting time on

Do not pretend you know my calendar, news, location or activities.
Use only the information provided.
"""

    return {
        "date": today,
        "briefing": ask_ai(prompt, "personal"),
        "pending_tasks": pending,
        "completed_tasks": completed
    }


# -------------------------
# TASK MANAGEMENT
# -------------------------

@app.get("/tasks")
def get_tasks():
    return {"tasks": tasks}


@app.post("/tasks")
def create_task(data: TaskCreate):
    global task_counter

    task = {
        "id": task_counter,
        "title": data.title,
        "priority": data.priority,
        "completed": False,
        "created_at": datetime.utcnow().isoformat()
    }

    tasks.append(task)
    task_counter += 1

    return task


@app.patch("/tasks/{task_id}")
def complete_task(task_id: int):
    for task in tasks:
        if task["id"] == task_id:
            task["completed"] = not task["completed"]
            return task

    raise HTTPException(status_code=404, detail="Task not found")


@app.delete("/tasks/{task_id}")
def delete_task(task_id: int):
    for index, task in enumerate(tasks):
        if task["id"] == task_id:
            tasks.pop(index)
            return {"success": True, "message": "Task deleted"}

    raise HTTPException(status_code=404, detail="Task not found")


# -------------------------
# AI TASK SUGGESTIONS
# -------------------------

@app.post("/suggest-tasks")
def suggest_tasks(data: ChatRequest):
    prompt = f"""
Based on this request, suggest 5 useful actionable tasks.

Request:
{data.message}

Give concise task titles.
Do not invent completed work.
"""

    return {
        "suggestions": ask_ai(prompt, data.mode)
    }
