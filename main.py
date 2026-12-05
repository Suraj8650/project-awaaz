
import os
import logging
from datetime import datetime, timezone
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from openai import (
    OpenAI,
    APIStatusError,
    APIConnectionError,
    APITimeoutError
)

# Authentication router
from auth import router as auth_router


# =========================================
# CONFIGURATION
# =========================================

logging.basicConfig(level=logging.INFO)

logger = logging.getLogger("awaaz")

APP_NAME = "Project Awaaz"
APP_VERSION = "6.1.0"

MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
API_KEY = os.getenv("OPENAI_API_KEY")

app = FastAPI(
    title="Project Awaaz API",
    version=APP_VERSION,
    description="Awaaz Personal Intelligence and Life Radar API"
)


# =========================================
# CORS CONFIGURATION
# =========================================

origins = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", "*").split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =========================================
# OPENAI CLIENT
# =========================================

client = (
    OpenAI(
        api_key=API_KEY,
        timeout=40.0,
        max_retries=1
    )
    if API_KEY
    else None
)


# =========================================
# AUTHENTICATION
# =========================================

app.include_router(auth_router)


# =========================================
# REQUEST MODELS
# =========================================

class ChatRequest(BaseModel):
    message: str = Field(
        min_length=1,
        max_length=12000
    )

    mode: Literal["personal", "business"] = "personal"


class ChatResponse(BaseModel):
    response: str
    model: str
    mode: str


class TaskCreate(BaseModel):
    title: str = Field(
        min_length=1,
        max_length=300
    )

    priority: Literal["low", "medium", "high"] = "medium"


class LifeRadarRequest(BaseModel):
    goals: list[str] = Field(
        default_factory=list,
        max_length=10
    )

    context: str = Field(
        default="",
        max_length=6000
    )

    mode: Literal["personal", "business"] = "personal"


# =========================================
# TEMPORARY TASK STORAGE
# =========================================

tasks = []
task_counter = 1


# =========================================
# A W A A Z  AI ENGINE
# =========================================

def ask_ai(message: str, mode: str = "personal") -> str:

    if not API_KEY or not client:
        logger.error("OPENAI_API_KEY is not configured")

        raise HTTPException(
            status_code=503,
            detail="AI is not configured. Check OPENAI_API_KEY in Render."
        )

    if mode == "business":

        system_prompt = """
You are Awaaz Business Intelligence.

You are an intelligent business assistant.

Your responsibilities:

- Business priorities
- Business planning and strategy
- Operations and productivity
- Decision support
- Opportunity identification
- Business growth ideas
- Problem solving

Think clearly and strategically.

Provide practical recommendations.

Never invent financial data, customers,
market research or completed work.

Clearly identify assumptions.

Help users make better decisions.
"""

    else:

        system_prompt = """
You are Awaaz Personal Intelligence.

You are an intelligent personal life assistant.

Your responsibilities:

- Understand personal priorities
- Organize daily activities
- Help with important decisions
- Manage tasks and goals
- Identify useful opportunities
- Support personal productivity
- Provide practical next steps
- Help users understand their situation

Be intelligent, supportive, clear and proactive.

Do not invent personal information.

Use only the context supplied by the user.

When appropriate, organize responses
into clear actionable steps.

Your purpose is to help people
think clearly and move forward.
"""

    try:

        result = client.chat.completions.create(
            model=MODEL,

            messages=[
                {
                    "role": "system",
                    "content": system_prompt
                },
                {
                    "role": "user",
                    "content": message
                }
            ],

            timeout=40
        )

        answer = result.choices[0].message.content

        if not answer:
            logger.warning("AI returned an empty response")

            raise HTTPException(
                status_code=502,
                detail="Awaaz received an empty AI response."
            )

        return answer

    except HTTPException:
        raise

    except APITimeoutError:

        logger.exception("OpenAI request timed out")

        raise HTTPException(
            status_code=504,
            detail="Awaaz AI request timed out. Please try again."
        )

    except APIConnectionError:

        logger.exception("OpenAI connection failed")

        raise HTTPException(
            status_code=503,
            detail="Awaaz could not connect to the AI provider."
        )

    except APIStatusError as error:

        logger.error(
            "OpenAI API error. Status: %s | Request ID: %s",
            error.status_code,
            error.request_id
        )

        raise HTTPException(
            status_code=502,
            detail=(
                f"AI provider returned an error "
                f"(HTTP {error.status_code})."
            )
        )

    except Exception:

        logger.exception("Unexpected Awaaz AI error")

        raise HTTPException(
            status_code=500,
            detail="Unexpected Awaaz AI engine error."
        )


# =========================================
# HOME ENDPOINT
# =========================================

@app.get("/")
def home():

    return {
        "app": APP_NAME,
        "version": APP_VERSION,
        "status": "running",
        "message": "Awaaz Intelligence Engine is running."
    }


# =========================================
# HEALTH CHECK
# =========================================

@app.get("/health")
def health():

    return {
        "status": "ok",
        "api_configured": bool(API_KEY),
        "model": MODEL,
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat()
    }


# =========================================
# AI CHAT ENDPOINT
# =========================================

@app.post("/chat", response_model=ChatResponse)
def chat(data: ChatRequest):

    response = ask_ai(
        data.message,
        data.mode
    )

    return ChatResponse(
        response=response,
        model=MODEL,
        mode=data.mode
    )


# =========================================
# DAILY BRIEFING
# =========================================

@app.get("/briefing")
def daily_briefing():

    today = datetime.now().strftime(
        "%A, %d %B %Y"
    )

    completed = sum(
        1 for task in tasks
        if task["completed"]
    )

    pending = sum(
        1 for task in tasks
        if not task["completed"]
    )

    prompt = f"""
Create today's practical briefing for {today}.

MY TASKS:

{tasks}

Completed tasks: {completed}
Pending tasks: {pending}

Organize the briefing into:

1. Today's overview
2. Three important priorities
3. What needs attention
4. A realistic schedule suggestion
5. One useful next move

Do not invent personal activities
or commitments.

Keep the briefing practical and useful.
"""

    briefing = ask_ai(
        prompt,
        "personal"
    )

    return {
        "date": today,
        "briefing": briefing,
        "pending_tasks": pending,
        "completed_tasks": completed
    }


# =========================================
# LIFE RADAR INTELLIGENCE
# =========================================

@app.post("/life-radar")
def life_radar(data: LifeRadarRequest):

    pending_tasks = [
        task for task in tasks
        if not task["completed"]
    ]

    completed_tasks = [
        task for task in tasks
        if task["completed"]
    ]

    task_summary = "\n".join(
        f"- {task['title']} | Priority: {task['priority']}"
        for task in pending_tasks
    )

    if not task_summary:
        task_summary = "No pending tasks have been added."

    goals_summary = "\n".join(
        f"- {goal}"
        for goal in data.goals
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

    radar = ask_ai(
        prompt,
        data.mode
    )

    return {
        "generated_at": datetime.now(
            timezone.utc
        ).isoformat(),

        "mode": data.mode,

        "pending_tasks": len(pending_tasks),

        "completed_tasks": len(completed_tasks),

        "goals_received": len(data.goals),

        "radar": radar
    }


# =========================================
# TASK MANAGEMENT
# =========================================

@app.get("/tasks")
def get_tasks():

    return {
        "tasks": tasks
    }


@app.post("/tasks")
def create_task(data: TaskCreate):

    global task_counter

    title = data.title.strip()

    if not title:
        raise HTTPException(
            status_code=422,
            detail="Task title cannot be empty."
        )

    task = {

        "id": task_counter,

        "title": title,

        "priority": data.priority,

        "completed": False,

        "created_at": datetime.now(
            timezone.utc
        ).isoformat()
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

    raise HTTPException(
        status_code=404,
        detail="Task not found."
    )


@app.delete("/tasks/{task_id}")
def delete_task(task_id: int):

    for index, task in enumerate(tasks):

        if task["id"] == task_id:

            tasks.pop(index)

            return {
                "success": True,
                "message": "Task deleted."
            }

    raise HTTPException(
        status_code=404,
        detail="Task not found."
    )


# =========================================
# AI TASK SUGGESTIONS
# =========================================

@app.post("/suggest-tasks")
def suggest_tasks(data: ChatRequest):

    prompt = f"""
Suggest 5 practical actionable tasks
based on this request:

{data.message}

Rules:

- Keep each task short.
- Prioritize practical actions.
- Do not claim any task is completed.
- Avoid repeating ideas.
- Make suggestions realistic.
"""

    suggestions = ask_ai(
        prompt,
        data.mode
    )

    return {
        "suggestions": suggestions,
        "mode": data.mode
    }


# =========================================
# END OF PROJECT AWAAZ API
# =========================================
