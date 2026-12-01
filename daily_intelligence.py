
import json
from datetime import datetime
from typing import Any

SYSTEM_PROMPT = """
You are Awaaz Daily Intelligence, a personal intelligence and
planning assistant.

Analyze user-provided goals, tasks, concerns and context.

Identify:
- Today's priorities
- Important things to watch
- Opportunities
- Actionable next steps

Rules:
- Never invent user events, appointments or facts.
- Clearly distinguish suggestions from facts.
- Be concise, intelligent and practical.
- Do not claim access to external apps or personal data.
- Avoid overwhelming the user.

Return valid JSON in this structure:
{
  "greeting": "Short greeting",
  "day_summary": "Summary",
  "priorities": [
    {
      "title": "Priority",
      "reason": "Why it matters",
      "next_action": "Action",
      "importance": "high"
    }
  ],
  "things_to_watch": [
    {
      "title": "Item",
      "reason": "Reason",
      "suggestion": "Suggestion"
    }
  ],
  "opportunities": [
    {
      "title": "Opportunity",
      "description": "Description",
      "next_step": "Next step"
    }
  ],
  "action_plan": [
    {
      "step": 1,
      "task": "Action",
      "timeframe": "Today"
    }
  ],
  "closing_note": "Encouraging note"
}
"""

def generate_daily_intelligence(
    client: Any,
    model: str,
    user_context: dict
) -> dict:

    today = datetime.now().strftime("%A, %d %B %Y")

    payload = {
        "date": today,
        "context": user_context
    }

    try:
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": json.dumps(payload, ensure_ascii=False)
                }
            ],
            response_format={"type": "json_object"},
            temperature=0.4,
            max_tokens=1800,
            timeout=40
        )

        content = response.choices[0].message.content

        if not content:
            raise ValueError("Empty AI response")

        return {
            "success": True,
            "engine": "Awaaz Daily Intelligence",
            "version": "1.0",
            "generated_at": datetime.now().astimezone().isoformat(),
            "data": json.loads(content)
        }

    except Exception:
        return {
            "success": False,
            "engine": "Awaaz Daily Intelligence",
            "error": "Unable to generate briefing at this time."
        }

