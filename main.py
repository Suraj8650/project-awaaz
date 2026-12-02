
import os
import logging
from datetime import datetime, timezone
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from openai import OpenAI

# Authentication router
from auth import router as auth_router

# -------------------------
# CONFIG
# -------------------------

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("awaaz")

APP_NAME = "Project Awaaz"
MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
API_KEY = os.getenv("OPENAI_API_KEY")

app = FastAPI(
    title="Project Awaaz API",
    version="6.0.0",
    description="Awaaz Personal Intelligence and Life Radar API"
)

# CORS
origins = os.getenv("CORS_ORIGINS", "*").split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in origins],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# OpenAI client
client = OpenAI(api_key=API_KEY) if API_KEY else None

# Connect authentication endpoints
app.include_router(auth_router)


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


class LifeRadarRequest(BaseModel):
    goals: list[str] = Field(default_factory=list, max_length=10)
    context: str = Field(default="", max_length=6000)
    mode: Literal["personal", "business"] = "personal"


# -------------------------
# TEMPORARY TASK STORAGE
# -------------------------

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
You are Awaaz Business Intelligence.

Help with:
- Business priorities
- Planning and strategy
- Operations
- Productivity
- Decisions
- Opportunities

Be practical, clear and structured.
Never invent financial data, customers or completed work.
Clearly label assumptions.
"""
    else:
        system_prompt = """
You are Awaaz Personal Intelligence.

Help users:
- Understand priorities
- Organize their day
- Think through decisions
- Manage tasks and goals
- Identify useful opportunities
- Make progress with practical next steps

Be intelligent, supportive, concise and proactive.
Do not invent personal information.
Use only context supplied to you.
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

        return (
            result.choices[0].message.content
            or "I couldn't generate a response."
        )

    except HTTPException:
        raise

    except Exception:
        logger.exception("AI request failed")
        raise HTTPException(
            status_code=502,
            detail="Awaaz AI could not complete the request."
        )


# -------------------------
# HOME AND HEALTH
# -------------------------

@app.get("/")
def home():
    return {
        "app": APP_NAME,
        "version": "6.0.0",
        "message": "Awaaz Intelligence Engine is running."
    }


@app.get("/health")
def health():
    return {
        "status": "ok",
        "api_configured": bool(API_KEY),
        "model": MODEL,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }


# -------------------------
# AI CHAT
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

    completed = sum(1 for task in tasks if task["completed"])
    pending = sum(1 for task in tasks if not task["completed"])

    prompt = f"""
Create today's practical briefing for {today}.

My tasks:
{tasks}

Completed: {completed}
Pending: {pending}

Organize the briefing into:
1. Today's overview
2. Three important priorities
3. What needs attention
4. A realistic schedule suggestion
5. One useful next move

Do not invent personal activities or commitments.
"""

    return {
        "date": today,
        "briefing": ask_ai(prompt, "personal"),
        "pending_tasks": pending,
        "completed_tasks": completed
    }


# -------------------------
# LIFE RADAR
# -------------------------

@app.post("/life-radar")
def life_radar(data: LifeRadarRequest):

    pending_tasks = [
        task for task in tasks if not task["completed"]
    ]

    completed_tasks = [
        task for task in tasks if task["completed"]
    ]

    task_summary = "\n".join(
        f"- {task['title']} | Priority: {task['priority']}"
        for task in pending_tasks
    )

    if not task_summary:
        task_summary = "No pending tasks have been added."

    goals_summary = "\n".join(
        f"- {goal}" for goal in data.goals
    )

    if not goals_summary:
        goals_summary = "No goals provided."

    prompt = f"""
Generate a Life Radar report for Awaaz.

USER GOALS:
{goals_summary}

USER CONTEXT:
{data.context or "No additional context provided."}

PENDING TASKS:
{task_summary}

COMPLETED TASK COUNT:
{len(completed_tasks)}

Create these sections:

FOCUS NOW
Identify the most useful priority.

UPCOMING
Identify what the user should prepare for.

NEEDS ATTENTION
Highlight pending tasks and blockers.

OPPORTUNITY RADAR
Suggest up to 3 useful opportunities.

NEXT MOVE
Give one specific achievable action.

Keep the response useful, realistic and easy to scan.
Mode: {data.mode}
"""

    radar = ask_ai(prompt, data.mode)

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "mode": data.mode,
        "pending_tasks": len(pending_tasks),
        "completed_tasks": len(completed_tasks),
        "goals_received": len(data.goals),
        "radar": radar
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
        "title": data.title.strip(),
        "priority": data.priority,
        "completed": False,
        "created_at": datetime.now(timezone.utc).isoformat()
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
Suggest 5 practical actionable tasks based on this request:

{data.message}

Rules:
- Keep each task short.
- Prioritize practical actions.
- Do not claim any task is completed.
- Avoid repeating ideas.
"""

    return {
        "suggestions": ask_ai(prompt, data.mode)
    }
