import hmac
import hashlib
import base64

import httpx

LINE_API_BASE = "https://api.line.me/v2/bot"


def verify_signature(body: bytes, signature: str, secret: str) -> bool:
    """Verify LINE webhook signature per LINE Messaging API spec."""
    expected = base64.b64encode(
        hmac.new(secret.encode(), body, hashlib.sha256).digest()
    ).decode()
    return hmac.compare_digest(expected, signature)


async def reply(reply_token: str, text: str, access_token: str) -> None:
    """Send a reply via LINE Reply API (uses short-lived reply token)."""
    async with httpx.AsyncClient(timeout=5.0) as client:
        response = await client.post(
            f"{LINE_API_BASE}/message/reply",
            headers={"Authorization": f"Bearer {access_token}"},
            json={
                "replyToken": reply_token,
                "messages": [{"type": "text", "text": text}],
            },
        )
        response.raise_for_status()


async def push(user_id: str, text: str, access_token: str) -> None:
    """Send a push message via LINE Push API (no reply token needed)."""
    async with httpx.AsyncClient(timeout=5.0) as client:
        response = await client.post(
            f"{LINE_API_BASE}/message/push",
            headers={"Authorization": f"Bearer {access_token}"},
            json={
                "to": user_id,
                "messages": [{"type": "text", "text": text}],
            },
        )
        response.raise_for_status()


async def get_profile_name(user_id: str, access_token: str) -> str:
    """Fetch display name from LINE profile API. Returns 'Unknown' on error."""
    async with httpx.AsyncClient(timeout=5.0) as client:
        response = await client.get(
            f"{LINE_API_BASE}/profile/{user_id}",
            headers={"Authorization": f"Bearer {access_token}"},
        )
        if response.status_code == 200:
            return response.json().get("displayName", "Unknown")
        return "Unknown"
