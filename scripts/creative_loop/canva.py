"""Canva Connect API client.

Uses CANVA_API_TOKEN. Endpoints used (available on Canva Pro tier):
- POST /rest/v1/asset-uploads             upload an asset (image)
- GET  /rest/v1/asset-uploads/{job_id}    poll upload completion
- POST /rest/v1/designs                   create design from existing template
- GET  /rest/v1/designs/{design_id}       get design metadata + elements
- PATCH design element endpoints          replace text/image (may be tier-gated)
- POST /rest/v1/folders                   create folder (fallback path)
- POST /rest/v1/folders/move              move asset into folder

If PATCH endpoints return 403/404 (tier gating), upload_to_user_folder
fallback drops assets into a Canva folder so user can drag them into the
template manually.
"""

import asyncio
import httpx

from app.config import settings


BASE_URL = "https://api.canva.com/rest/v1"
TIMEOUT = httpx.Timeout(30.0, connect=5.0)
POLL_INTERVAL_S = 2.0
POLL_TIMEOUT_S = 60.0


class CanvaError(RuntimeError):
    pass


class CanvaTierError(CanvaError):
    """Raised when an endpoint is unavailable on the current Canva tier."""


def _headers() -> dict:
    return {
        "Authorization": f"Bearer {settings.canva_api_token}",
        "Content-Type": "application/json",
    }


_client = httpx.AsyncClient(timeout=TIMEOUT, headers=_headers() if settings.canva_api_token else {})


async def upload_asset(image_bytes: bytes, name: str) -> str:
    """Upload an image asset, poll until done. Returns asset_id."""
    payload = {
        "name_base64": _b64(name),
        "data": _b64_bytes(image_bytes),
    }
    resp = await _client.post(f"{BASE_URL}/asset-uploads", json=payload)
    if not resp.is_success:
        raise CanvaError(f"upload start failed: {resp.status_code} {resp.text[:200]}")

    job = resp.json().get("job", {})
    job_id = job.get("id")
    status = job.get("status")
    if status == "success":
        return job["asset"]["id"]

    elapsed = 0.0
    while elapsed < POLL_TIMEOUT_S:
        await asyncio.sleep(POLL_INTERVAL_S)
        elapsed += POLL_INTERVAL_S
        poll = await _client.get(f"{BASE_URL}/asset-uploads/{job_id}")
        if not poll.is_success:
            raise CanvaError(f"upload poll failed: {poll.status_code} {poll.text[:200]}")
        body = poll.json().get("job", {})
        if body.get("status") == "success":
            return body["asset"]["id"]
        if body.get("status") == "failed":
            raise CanvaError(f"upload failed: {body}")
    raise CanvaError(f"upload timed out after {POLL_TIMEOUT_S}s")


async def create_design_from_template(template_id: str) -> dict:
    """Create a new design as a copy of the given template. Returns
    {design_id, edit_url}. edit_url is valid 30 days for the requesting user.
    """
    payload = {"design_type": {"type": "copied_design", "copied_design_id": template_id}}
    resp = await _client.post(f"{BASE_URL}/designs", json=payload)
    if not resp.is_success:
        raise CanvaError(f"create design failed: {resp.status_code} {resp.text[:200]}")
    body = resp.json().get("design", {})
    return {
        "design_id": body.get("id"),
        "edit_url": body.get("urls", {}).get("edit_url"),
    }


async def get_design(design_id: str) -> dict:
    """Fetch design metadata including elements (with their IDs)."""
    resp = await _client.get(f"{BASE_URL}/designs/{design_id}")
    if not resp.is_success:
        raise CanvaError(f"get design failed: {resp.status_code} {resp.text[:200]}")
    return resp.json()


async def replace_text_element(design_id: str, element_id: str, text: str) -> None:
    """PATCH a text element's content. Raises CanvaTierError on 403/404."""
    url = f"{BASE_URL}/designs/{design_id}/elements/{element_id}"
    resp = await _client.patch(url, json={"text": text})
    if resp.status_code in (403, 404):
        raise CanvaTierError(f"replace_text not available on this Canva tier: {resp.status_code}")
    if not resp.is_success:
        raise CanvaError(f"replace_text failed: {resp.status_code} {resp.text[:200]}")


async def replace_image_element(design_id: str, element_id: str, asset_id: str) -> None:
    """PATCH an image element to use a different asset. Raises CanvaTierError on 403/404."""
    url = f"{BASE_URL}/designs/{design_id}/elements/{element_id}"
    resp = await _client.patch(url, json={"asset_id": asset_id})
    if resp.status_code in (403, 404):
        raise CanvaTierError(f"replace_image not available on this Canva tier: {resp.status_code}")
    if not resp.is_success:
        raise CanvaError(f"replace_image failed: {resp.status_code} {resp.text[:200]}")


async def upload_to_user_folder(folder_name: str, asset_ids: list[str]) -> str:
    """Fallback when PATCH unavailable: create a folder, move assets into it,
    return folder URL so user can find assets in Canva editor.
    """
    create_resp = await _client.post(f"{BASE_URL}/folders", json={"name": folder_name})
    if not create_resp.is_success:
        raise CanvaError(f"create folder failed: {create_resp.status_code} {create_resp.text[:200]}")
    folder = create_resp.json().get("folder", {})
    folder_id = folder.get("id")

    for asset_id in asset_ids:
        move = await _client.post(
            f"{BASE_URL}/folders/move",
            json={"item_id": asset_id, "to_folder_id": folder_id},
        )
        if not move.is_success:
            raise CanvaError(f"move asset {asset_id} failed: {move.status_code}")

    return f"https://www.canva.com/folders/{folder_id}"


def _b64(s: str) -> str:
    import base64
    return base64.b64encode(s.encode("utf-8")).decode("ascii")


def _b64_bytes(b: bytes) -> str:
    import base64
    return base64.b64encode(b).decode("ascii")
