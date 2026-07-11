import json

from fastapi import FastAPI, Request, HTTPException, Header

from app import line_client
from app.config import settings
from app.handlers import handle_follow, handle_message

app = FastAPI(title="AI Admissions Agent")


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/webhook")
async def webhook(request: Request, x_line_signature: str = Header(None)):
    body = await request.body()

    if not x_line_signature or not line_client.verify_signature(
        body, x_line_signature, settings.line_channel_secret
    ):
        raise HTTPException(status_code=400, detail="Invalid signature")

    data = json.loads(body)

    for event in data.get("events", []):
        event_type = event.get("type")
        user_id = event.get("source", {}).get("userId")
        if not user_id:
            continue

        display_name = await line_client.get_profile_name(
            user_id, access_token=settings.line_channel_access_token
        )

        if event_type == "follow":
            ref = event.get("referral", {}).get("ref") if event.get("referral") else None
            await handle_follow(user_id=user_id, ref=ref, display_name=display_name)

        elif event_type == "message" and event.get("message", {}).get("type") == "text":
            await handle_message(
                user_id=user_id,
                reply_token=event["replyToken"],
                text=event["message"]["text"],
                display_name=display_name,
            )

    return {"status": "ok"}
