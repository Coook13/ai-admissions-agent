import json
import hmac
import hashlib
import base64
from unittest.mock import AsyncMock, patch
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health_returns_ok():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_webhook_rejects_invalid_signature():
    body = json.dumps({"events": []}).encode()
    response = client.post(
        "/webhook",
        content=body,
        headers={"X-Line-Signature": "invalid"},
    )
    assert response.status_code == 400


def test_webhook_accepts_valid_signature_and_processes_follow_event():
    secret = "test_secret"
    body_dict = {
        "events": [
            {
                "type": "follow",
                "source": {"userId": "Uparent"},
                "follow": {"isUnblocked": False},
                "referral": {"ref": "fb-ad-001"},
            }
        ]
    }
    body = json.dumps(body_dict).encode()
    sig = base64.b64encode(
        hmac.new(secret.encode(), body, hashlib.sha256).digest()
    ).decode()

    with patch("app.main.settings") as mock_settings, \
         patch("app.main.handle_follow", new_callable=AsyncMock) as mock_follow, \
         patch("app.main.line_client.get_profile_name", new_callable=AsyncMock) as mock_name:
        mock_settings.line_channel_secret = secret
        mock_settings.line_channel_access_token = "tok"
        mock_name.return_value = "คุณแม่"

        response = client.post(
            "/webhook",
            content=body,
            headers={"X-Line-Signature": sig},
        )

    assert response.status_code == 200
    mock_follow.assert_called_once_with(
        user_id="Uparent",
        ref="fb-ad-001",
        display_name="คุณแม่",
    )


def test_webhook_processes_message_event():
    secret = "test_secret"
    body_dict = {
        "events": [
            {
                "type": "message",
                "source": {"userId": "Uparent"},
                "replyToken": "tok123",
                "message": {"type": "text", "text": "ค่าเทอม?"},
            }
        ]
    }
    body = json.dumps(body_dict).encode()
    sig = base64.b64encode(
        hmac.new(secret.encode(), body, hashlib.sha256).digest()
    ).decode()

    with patch("app.main.settings") as mock_settings, \
         patch("app.main.handle_message", new_callable=AsyncMock) as mock_msg, \
         patch("app.main.line_client.get_profile_name", new_callable=AsyncMock) as mock_name:
        mock_settings.line_channel_secret = secret
        mock_settings.line_channel_access_token = "tok"
        mock_name.return_value = "คุณแม่"

        response = client.post(
            "/webhook",
            content=body,
            headers={"X-Line-Signature": sig},
        )

    assert response.status_code == 200
    mock_msg.assert_called_once_with(
        user_id="Uparent",
        reply_token="tok123",
        text="ค่าเทอม?",
        display_name="คุณแม่",
    )
