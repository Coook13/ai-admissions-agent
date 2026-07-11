import hmac
import hashlib
import base64
import pytest
from unittest.mock import AsyncMock, patch
from app.line_client import verify_signature, reply, push, get_profile_name


def test_verify_signature_valid():
    body = b'{"events":[]}'
    secret = "test_secret_123"
    expected_sig = base64.b64encode(
        hmac.new(secret.encode(), body, hashlib.sha256).digest()
    ).decode()
    assert verify_signature(body, expected_sig, secret) is True


def test_verify_signature_invalid():
    body = b'{"events":[]}'
    secret = "test_secret_123"
    assert verify_signature(body, "wrong_signature", secret) is False


def test_verify_signature_tampered_body():
    body = b'{"events":[]}'
    tampered = b'{"events":[{"fake":true}]}'
    secret = "test_secret_123"
    sig = base64.b64encode(
        hmac.new(secret.encode(), body, hashlib.sha256).digest()
    ).decode()
    assert verify_signature(tampered, sig, secret) is False


@pytest.mark.asyncio
async def test_reply_sends_correct_payload():
    mock_response = AsyncMock()
    mock_response.status_code = 200
    with patch("app.line_client.httpx.AsyncClient") as mock_client:
        instance = mock_client.return_value.__aenter__.return_value
        instance.post = AsyncMock(return_value=mock_response)

        await reply("reply_token_abc", "สวัสดีค่ะ", access_token="test_token")

        instance.post.assert_called_once()
        call = instance.post.call_args
        assert call[0][0] == "https://api.line.me/v2/bot/message/reply"
        assert call[1]["headers"]["Authorization"] == "Bearer test_token"
        assert call[1]["json"]["replyToken"] == "reply_token_abc"
        assert call[1]["json"]["messages"][0]["text"] == "สวัสดีค่ะ"


@pytest.mark.asyncio
async def test_push_sends_correct_payload():
    mock_response = AsyncMock()
    mock_response.status_code = 200
    with patch("app.line_client.httpx.AsyncClient") as mock_client:
        instance = mock_client.return_value.__aenter__.return_value
        instance.post = AsyncMock(return_value=mock_response)

        await push("Uxxxxxxxxx", "New lead!", access_token="test_token")

        call = instance.post.call_args
        assert call[0][0] == "https://api.line.me/v2/bot/message/push"
        assert call[1]["json"]["to"] == "Uxxxxxxxxx"
        assert call[1]["json"]["messages"][0]["text"] == "New lead!"


@pytest.mark.asyncio
async def test_get_profile_name_returns_display_name():
    mock_response = AsyncMock()
    mock_response.status_code = 200
    mock_response.json = lambda: {"displayName": "ผู้ปกครอง", "userId": "Uxxx"}
    with patch("app.line_client.httpx.AsyncClient") as mock_client:
        instance = mock_client.return_value.__aenter__.return_value
        instance.get = AsyncMock(return_value=mock_response)

        name = await get_profile_name("Uxxxxxxxxx", access_token="test_token")
        assert name == "ผู้ปกครอง"


@pytest.mark.asyncio
async def test_get_profile_name_fallback_on_error():
    mock_response = AsyncMock()
    mock_response.status_code = 404
    with patch("app.line_client.httpx.AsyncClient") as mock_client:
        instance = mock_client.return_value.__aenter__.return_value
        instance.get = AsyncMock(return_value=mock_response)

        name = await get_profile_name("Uxxxxxxxxx", access_token="test_token")
        assert name == "Unknown"
