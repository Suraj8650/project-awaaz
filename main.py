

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

from auth import router as auth_router


# =========================================
# CONFIGURATION
# =========================================

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO").upper(),
    format="%(asctime)s %(levelname)s %(name)s: %(message)s"
)

logger = logging.getLogger("awaaz")

APP_NAME = "Project Awaaz"
APP_VERSION = "6.1.1"

MODEL = os.getenv(
    "OPENAI_MODEL",
    "gpt-4o-mini"
).strip()

# Read and normalize the key at process startup.
API_KEY = os.getenv(
    "OPENAI_API_KEY",
    ""
).strip()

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
    for origin in os.getenv(
        "CORS_ORIGINS",
        "*"
    ).split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins or ["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =========================================
# OPENAI CLIENT
# =========================================

client = None

if API_KEY:

    if API_KEY.lower().startswith("bearer "):

        logger.error(
            "OPENAI_API_KEY appears to contain a Bearer prefix. "
            "Store only the API key in Render."
        )

    else:

        try:

            client = OpenAI(
                api_key=API_KEY,
                timeout=40.0,
                max_retries=0
            )

            logger.info(
                "OpenAI client initialized. Model: %s",
                MODEL
            )

        except Exception:

            logger.exception(
                "OpenAI client initialization failed"
            )

else:

    logger.error(
        "OPENAI_API_KEY is missing or empty."
    )


# =========================================
# AUTHENTICATION
# =========================================

app.include_router(auth_router)


# =========================================
# REQUEST MODELS
# =========================================

class ChatHistoryItem(BaseModel):

    role: Literal["user", "assistant"]

    content: str = Field(
        min_length=1,
        max_length=12000
    )


class ChatRequest(BaseModel):

    message: str = Field(
        min_length=1,
        max_length=12000
    )

    mode: Literal[
        "personal",
        "business"
    ] = "personal"

    history: list[ChatHistoryItem] = Field(
        default_factory=list,
        max_length=20
    )

    language: str = Field(
        default="auto",
        max_length=30
    )


class ChatResponse(BaseModel):

    response: str

    model: str

    mode: str


class TaskCreate(BaseModel):

    title: str = Field(
        min_length=1,
        max_length=300
    )

    priority: Literal[
        "low",
        "medium",
        "high"
    ] = "medium"


class LifeRadarRequest(BaseModel):

    goals: list[str] = Field(
        default_factory=list,
        max_length=10
    )

    context: str = Field(
        default="",
        max_length=6000
    )

    mode: Literal[
        "personal",
        "business"
    ] = "personal"


# =========================================
# TEMPORARY TASK STORAGE
# =========================================

tasks = []

task_counter = 1


# =========================================
# AI SYSTEM PROMPTS
# =========================================

PERSONAL_PROMPT = """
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


BUSINESS_PROMPT = """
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


# =========================================
# AI ENGINE
# =========================================

def ask_ai(
    message: str,
    mode: str = "personal",
    history=None,
    language: str = "auto"
) -> str:

    if not API_KEY or not client:

        logger.error(
            "AI request rejected: API client is not configured."
        )

        raise HTTPException(
            status_code=503,
            detail=(
                "Awaaz AI is not configured. "
                "Check the OPENAI_API_KEY environment variable."
            )
        )

    if mode not in ("personal", "business"):

        raise HTTPException(
            status_code=422,
            detail="Invalid Awaaz mode."
        )

    system_prompt = (
        BUSINESS_PROMPT
        if mode == "business"
        else PERSONAL_PROMPT
    )

    if language and language.lower() != "auto":

        system_prompt += (
            "\n\nRespond using this language preference: "
            + language
        )

    messages = [
        {
            "role": "system",
            "content": system_prompt
        }
    ]

    # Add previous conversation context.
    if history:

        safe_history = history[-20:]

        for item in safe_history:

            role = (
                item.role
                if isinstance(item, ChatHistoryItem)
                else item.get("role")
            )

            content = (
                item.content
                if isinstance(item, ChatHistoryItem)
                else item.get("content")
            )

            if (
                role in ("user", "assistant")
                and isinstance(content, str)
                and content.strip()
            ):

                # The frontend already includes the current
                # message in its history. Avoid sending it twice.
                if (
                    role == "user"
                    and content.strip() == message.strip()
                    and item == safe_history[-1]
                ):
                    continue

                messages.append({
                    "role": role,
                    "content": content
                })

    messages.append({
        "role": "user",
        "content": message
    })

    try:

        result = client.chat.completions.create(
            model=MODEL,
            messages=messages
        )

        if not result.choices:

            logger.error(
                "OpenAI returned no completion choices."
            )

            raise HTTPException(
                status_code=502,
                detail="Awaaz received no AI completion."
            )

        answer = result.choices[0].message.content

        if not answer or not answer.strip():

            logger.warning(
                "OpenAI returned an empty response."
            )

            raise HTTPException(
                status_code=502,
                detail="Awaaz received an empty AI response."
            )

        logger.info(
            "AI request successful. Model: %s | Request ID: %s",
            MODEL,
            getattr(result, "_request_id", None)
        )

        return answer.strip()

    except HTTPException:

        raise

    except APITimeoutError:

        logger.exception(
            "OpenAI request timed out."
        )

        raise HTTPException(
            status_code=504,
            detail="Awaaz AI request timed out. Please try again."
        )

    except APIConnectionError:

        logger.exception(
            "OpenAI connection failed."
        )

        raise HTTPException(
            status_code=503,
            detail="Awaaz could not connect to the AI provider."
        )

    except APIStatusError as error:

        status_code = error.status_code

        error_code = getattr(
            error,
            "code",
            None
        )

        error_type = getattr(
            error,
            "type",
            None
        )

        error_message = getattr(
            error,
            "message",
            None
        )

        logger.error(
            "OPENAI PROVIDER ERROR | "
            "HTTP: %s | CODE: %s | TYPE: %s | "
            "MESSAGE: %s | REQUEST ID: %s",
            status_code,
            error_code,
            error_type,
            str(error_message or error)[:1000],
            getattr(error, "request_id", None)
        )

        if status_code == 401:

            detail = (
                "OpenAI authentication failed (401). "
                "Check the API key, project access and "
                "organization configuration in Render."
            )

        elif status_code == 403:

            detail = (
                "OpenAI access was denied (403). "
                "Check project permissions and model access."
            )

        elif status_code == 429:

            detail = (
                "OpenAI rate limit or quota error (429). "
                "Check API usage and billing limits."
            )

        else:

            detail = (
                f"AI provider returned an error "
                f"(HTTP {status_code}). "
                f"Check backend logs for diagnostics."
            )

        raise HTTPException(
            status_code=502,
            detail=detail
        )

    except Exception:

        logger.exception(
            "Unexpected Awaaz AI engine error."
        )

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
        "app": APP_NAME,
        "version": APP_VERSION,
        "status": "ok",
        "api_configured": bool(API_KEY and client),
        "api_key_present": bool(API_KEY),
        "provider_authentication": "not_tested",
        "model": MODEL,
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat()
    }


# =========================================
# AI CHAT ENDPOINT
# =========================================

@app.post(
    "/chat",
    response_model=ChatResponse
)
def chat(data: ChatRequest):

    response = ask_ai(
        message=data.message,
        mode=data.mode,
        history=data.history,
        language=data.language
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

        task_summary = (
            "No pending tasks have been added."
        )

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
        data.mode,
        history=data.history,
        language=data.language
    )

    return {
        "suggestions": suggestions,
        "mode": data.mode
    }


# =========================================
# END OF PROJECT AWAAZ API
# =========================================
