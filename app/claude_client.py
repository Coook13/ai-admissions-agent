import json
from anthropic import AsyncAnthropic
from app.config import settings

client = AsyncAnthropic(api_key=settings.anthropic_api_key)

MODEL = "claude-haiku-4-5-20251001"


async def get_response(
    system_prompt: str,
    history: list[dict],
    new_message: str,
) -> dict:
    """Call Claude API with structured JSON response.

    Returns dict with keys: reply (str), status (str), extracted (dict).
    On JSON parse failure, wraps raw text as reply.
    """
    messages = history + [{"role": "user", "content": new_message}]
    response = await client.messages.create(
        model=MODEL,
        max_tokens=500,
        system=system_prompt,
        messages=messages,
    )
    text = response.content[0].text.strip()
    try:
        parsed = json.loads(text)
        return {
            "reply": parsed.get("reply", text),
            "status": parsed.get("status", "active"),
            "extracted": parsed.get("extracted", {"grade": None, "visit_day": None}),
        }
    except json.JSONDecodeError:
        return {
            "reply": text,
            "status": "active",
            "extracted": {"grade": None, "visit_day": None},
        }


def _strip_fences(text: str) -> str:
    text = text.strip()
    if text.startswith("```"):
        text = text.split("```")[1]
        if text.startswith("json"):
            text = text[4:]
    return text.strip()


async def generate_ad_copy_batch(
    school: dict,
    event: dict,
    aesthetic: dict,
    count: int = 6,
    seeds: list[dict] | None = None,
) -> list[dict]:
    """Generate `count` ad copy variations in a single Claude call.

    Returns list of dicts with keys: primary_text, headline, description, cta,
    angle, image_prompt. `seeds` (winners from previous round) trigger variation
    mode: 4 close to seeds + 2 wildcards.

    Raises ValueError if response can't be parsed.
    """
    factual = event.get("factual", {})
    if seeds:
        seed_block = json.dumps(seeds, ensure_ascii=False, indent=2)
        directive = (
            f"The user picked these {len(seeds)} variation(s) as winners:\n{seed_block}\n\n"
            f"Generate {count} new variations: {count - 2} should stay close to the winners "
            f"(same vibe, fresh wording) and 2 should be wildcards (same factual info, "
            f"completely different angle/tone)."
        )
    else:
        directive = (
            f"Generate {count} variations spanning 3 angles "
            f"(community/warmth, bilingual/academic, urgency/limited spots), 2 tones each."
        )

    diff_str = ", ".join(school.get("differentiators", []))
    prompt = f"""You are writing Facebook ad copy in Thai for {school['name']} ({school.get('name_en', '')}), a school in {school.get('location', '')}.

Event: {event.get('event_name', '')}
Date: {factual.get('date', '')}  Time: {factual.get('time', '')}
Location: {factual.get('location', '')}
Capacity: {factual.get('capacity', '')}
Activities: {factual.get('activities', '')}

Aesthetic direction:
- Theme: {aesthetic.get('theme', '')}
- Mood: {aesthetic.get('mood', '')}
- Color hint: {aesthetic.get('color_hint', '')}
- Background image subject: {aesthetic.get('image_subject', '')}

School differentiators: {diff_str}

{directive}

Return ONLY valid JSON in this exact shape (no markdown):
{{
  "variations": [
    {{
      "primary_text": "1-2 Thai sentences, conversational, max 90 chars",
      "headline": "Thai headline, max 40 chars, punchy",
      "description": "1 line Thai, max 30 chars",
      "cta": "ส่ง LINE หาเรา",
      "angle": "community | bilingual | urgency | wildcard",
      "image_prompt": "English prompt for image generation, describing the BACKGROUND scene only (no text overlay), aligned with the aesthetic direction above"
    }}
  ]
}}
"""
    response = await client.messages.create(
        model=MODEL,
        max_tokens=2500,
        messages=[{"role": "user", "content": prompt}],
    )
    raw = _strip_fences(response.content[0].text)
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Claude returned unparseable JSON: {raw[:200]}") from exc
    variations = parsed.get("variations", [])
    if not isinstance(variations, list) or len(variations) == 0:
        raise ValueError(f"Expected non-empty variations list, got: {parsed}")
    return variations
