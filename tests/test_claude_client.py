import json
import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from app.claude_client import get_response, generate_ad_copy_batch


@pytest.mark.asyncio
async def test_get_response_returns_parsed_json():
    mock_message = MagicMock()
    mock_message.content = [MagicMock(text='{"reply": "สวัสดีค่ะ", "status": "active", "extracted": {"grade": null, "visit_day": null}}'.replace("null", '"__NULL__"'))]
    # Use real null in JSON:
    mock_message.content = [MagicMock(text='{"reply": "สวัสดีค่ะ", "status": "active", "extracted": {"grade": null, "visit_day": null}}')]

    with patch("app.claude_client.client") as mock_client:
        mock_client.messages.create = AsyncMock(return_value=mock_message)

        result = await get_response(
            system_prompt="You are an assistant",
            history=[],
            new_message="Hello",
        )

        assert result["reply"] == "สวัสดีค่ะ"
        assert result["status"] == "active"
        assert result["extracted"]["grade"] is None
        assert result["extracted"]["visit_day"] is None


@pytest.mark.asyncio
async def test_get_response_handles_malformed_json():
    mock_message = MagicMock()
    mock_message.content = [MagicMock(text='not valid json at all')]

    with patch("app.claude_client.client") as mock_client:
        mock_client.messages.create = AsyncMock(return_value=mock_message)

        result = await get_response(
            system_prompt="You are an assistant",
            history=[],
            new_message="Hello",
        )

        assert result["reply"] == "not valid json at all"
        assert result["status"] == "active"
        assert result["extracted"] == {"grade": None, "visit_day": None}


@pytest.mark.asyncio
async def test_get_response_passes_history_correctly():
    mock_message = MagicMock()
    mock_message.content = [MagicMock(text='{"reply": "ok", "status": "active", "extracted": {"grade": null, "visit_day": null}}')]

    with patch("app.claude_client.client") as mock_client:
        mock_client.messages.create = AsyncMock(return_value=mock_message)

        history = [
            {"role": "user", "content": "Hi"},
            {"role": "assistant", "content": "Hello back"},
        ]
        await get_response("sys", history, "How are you?")

        call_kwargs = mock_client.messages.create.call_args[1]
        messages = call_kwargs["messages"]
        assert len(messages) == 3
        assert messages[0] == {"role": "user", "content": "Hi"}
        assert messages[1] == {"role": "assistant", "content": "Hello back"}
        assert messages[2] == {"role": "user", "content": "How are you?"}


SAMPLE_SCHOOL = {
    "name": "โรงเรียนนอร์ธเกต",
    "name_en": "Northgate International School",
    "location": "กรุงเทพฯ",
    "grades": "อนุบาล – ป.6",
    "differentiators": ["เรียนสองภาษา", "ห้องเรียนเล็ก"],
}

SAMPLE_EVENT = {
    "event_name": "Open House — May 15",
    "factual": {
        "date": "2026-05-15",
        "time": "09:00–12:00",
        "location": "โรงเรียนนอร์ธเกต",
        "capacity": "30 ครอบครัว",
        "activities": "ทัวร์, พบครู",
        "cta_url_ref": "fb-openhouse",
    },
}

SAMPLE_AESTHETIC = {
    "theme": "warm pastels",
    "mood": "welcoming",
    "color_hint": "cream + sage",
    "image_subject": "happy children",
}


def _batch_response(n: int = 6) -> str:
    items = [
        {
            "primary_text": f"primary {i}",
            "headline": f"headline {i}",
            "description": f"desc {i}",
            "cta": "ส่ง LINE หาเรา",
            "angle": ["community", "bilingual", "urgency"][i % 3],
            "image_prompt": f"prompt {i}",
        }
        for i in range(n)
    ]
    return json.dumps({"variations": items})


@pytest.mark.asyncio
async def test_generate_ad_copy_batch_returns_six_variations():
    mock_message = MagicMock()
    mock_message.content = [MagicMock(text=_batch_response(6))]
    with patch("app.claude_client.client") as mock_client:
        mock_client.messages.create = AsyncMock(return_value=mock_message)
        result = await generate_ad_copy_batch(SAMPLE_SCHOOL, SAMPLE_EVENT, SAMPLE_AESTHETIC)
        assert len(result) == 6
        assert all("primary_text" in v and "headline" in v and "image_prompt" in v for v in result)
        assert result[0]["primary_text"] == "primary 0"


@pytest.mark.asyncio
async def test_generate_ad_copy_batch_strips_markdown_fences():
    fenced = f"```json\n{_batch_response(6)}\n```"
    mock_message = MagicMock()
    mock_message.content = [MagicMock(text=fenced)]
    with patch("app.claude_client.client") as mock_client:
        mock_client.messages.create = AsyncMock(return_value=mock_message)
        result = await generate_ad_copy_batch(SAMPLE_SCHOOL, SAMPLE_EVENT, SAMPLE_AESTHETIC)
        assert len(result) == 6


@pytest.mark.asyncio
async def test_generate_ad_copy_batch_passes_seeds_in_prompt():
    mock_message = MagicMock()
    mock_message.content = [MagicMock(text=_batch_response(6))]
    seeds = [{"headline": "winner A", "primary_text": "winner copy A"}]
    with patch("app.claude_client.client") as mock_client:
        mock_client.messages.create = AsyncMock(return_value=mock_message)
        await generate_ad_copy_batch(SAMPLE_SCHOOL, SAMPLE_EVENT, SAMPLE_AESTHETIC, seeds=seeds)
        call_kwargs = mock_client.messages.create.call_args[1]
        prompt_text = call_kwargs["messages"][0]["content"]
        assert "winner A" in prompt_text
        assert "wildcard" in prompt_text.lower()


@pytest.mark.asyncio
async def test_generate_ad_copy_batch_raises_on_unparseable():
    mock_message = MagicMock()
    mock_message.content = [MagicMock(text="totally not json")]
    with patch("app.claude_client.client") as mock_client:
        mock_client.messages.create = AsyncMock(return_value=mock_message)
        with pytest.raises(ValueError):
            await generate_ad_copy_batch(SAMPLE_SCHOOL, SAMPLE_EVENT, SAMPLE_AESTHETIC)
