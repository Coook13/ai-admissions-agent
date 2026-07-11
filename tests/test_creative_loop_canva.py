import pytest
import httpx
from unittest.mock import AsyncMock, patch, MagicMock

from scripts.creative_loop.canva import (
    upload_asset,
    create_design_from_template,
    get_design,
    replace_text_element,
    replace_image_element,
    upload_to_user_folder,
    CanvaError,
    CanvaTierError,
)


def _mock_response(status_code: int, json_body: dict | None = None):
    resp = MagicMock(spec=httpx.Response)
    resp.status_code = status_code
    resp.is_success = 200 <= status_code < 300
    resp.json = MagicMock(return_value=json_body or {})
    resp.text = str(json_body)
    return resp


@pytest.mark.asyncio
async def test_upload_asset_polls_until_complete():
    upload_resp = _mock_response(200, {"job": {"id": "JOB1", "status": "in_progress"}})
    poll_done = _mock_response(200, {"job": {"id": "JOB1", "status": "success", "asset": {"id": "ASSET123"}}})

    with patch("scripts.creative_loop.canva._client") as mock_client:
        mock_client.post = AsyncMock(return_value=upload_resp)
        mock_client.get = AsyncMock(return_value=poll_done)
        asset_id = await upload_asset(b"\x89PNGfakebytes", "test.png")
        assert asset_id == "ASSET123"


@pytest.mark.asyncio
async def test_upload_asset_raises_canva_error_on_failure():
    fail_resp = _mock_response(500, {"error": "internal"})
    with patch("scripts.creative_loop.canva._client") as mock_client:
        mock_client.post = AsyncMock(return_value=fail_resp)
        with pytest.raises(CanvaError):
            await upload_asset(b"x", "test.png")


@pytest.mark.asyncio
async def test_create_design_from_template_returns_id_and_edit_url():
    body = {
        "design": {
            "id": "DESIGN_NEW",
            "urls": {"edit_url": "https://canva.com/design/DESIGN_NEW/edit"},
        }
    }
    resp = _mock_response(200, body)
    with patch("scripts.creative_loop.canva._client") as mock_client:
        mock_client.post = AsyncMock(return_value=resp)
        result = await create_design_from_template("TEMPLATE_ID")
        assert result["design_id"] == "DESIGN_NEW"
        assert result["edit_url"] == "https://canva.com/design/DESIGN_NEW/edit"


@pytest.mark.asyncio
async def test_get_design_returns_elements():
    body = {
        "design": {
            "id": "D1",
            "elements": [
                {"id": "E1", "type": "text", "text": "Hello"},
                {"id": "E2", "type": "image", "asset_id": "A1"},
            ],
        }
    }
    with patch("scripts.creative_loop.canva._client") as mock_client:
        mock_client.get = AsyncMock(return_value=_mock_response(200, body))
        result = await get_design("D1")
        assert len(result["design"]["elements"]) == 2


@pytest.mark.asyncio
async def test_replace_text_element_raises_tier_error_on_403():
    with patch("scripts.creative_loop.canva._client") as mock_client:
        mock_client.patch = AsyncMock(return_value=_mock_response(403, {"error": "forbidden"}))
        with pytest.raises(CanvaTierError):
            await replace_text_element("D1", "E1", "new text")


@pytest.mark.asyncio
async def test_replace_image_element_raises_tier_error_on_404():
    with patch("scripts.creative_loop.canva._client") as mock_client:
        mock_client.patch = AsyncMock(return_value=_mock_response(404, {"error": "not found"}))
        with pytest.raises(CanvaTierError):
            await replace_image_element("D1", "E1", "ASSET1")


@pytest.mark.asyncio
async def test_replace_text_element_succeeds_on_200():
    with patch("scripts.creative_loop.canva._client") as mock_client:
        mock_client.patch = AsyncMock(return_value=_mock_response(200, {"ok": True}))
        await replace_text_element("D1", "E1", "new text")  # no raise


@pytest.mark.asyncio
async def test_upload_to_user_folder_returns_folder_url():
    folder_body = {"folder": {"id": "FOLDER1", "name": "ad-x"}}
    move_resp = _mock_response(200, {"ok": True})
    with patch("scripts.creative_loop.canva._client") as mock_client:
        mock_client.post = AsyncMock(side_effect=[
            _mock_response(200, folder_body),  # create folder
            move_resp, move_resp,              # move two assets
        ])
        url = await upload_to_user_folder("ad-x", ["A1", "A2"])
        assert "FOLDER1" in url
