"""Google Drive client for the school photo library.

Uses the existing service account from GOOGLE_SERVICE_ACCOUNT_JSON.
School shares the photo folder with the service account email
(found in the service account JSON's `client_email` field) — this is
simpler than expanding the service account's domain-wide scope.

The folder structure under DRIVE_PHOTO_FOLDER_ID becomes tag paths:
  School-Photos/
    logo/                  -> tag "logo"
    candid/classroom/      -> tag "candid/classroom"
    students/              -> tag "students"
"""

import asyncio
import json
from dataclasses import dataclass
from typing import Optional

from googleapiclient.discovery import build
from google.oauth2.service_account import Credentials

from app.config import settings


SCOPES = ["https://www.googleapis.com/auth/drive.readonly"]
MAX_PHOTO_BYTES = 50 * 1024 * 1024


@dataclass
class PhotoMeta:
    file_id: str
    name: str
    mime: str
    tag: str
    size: int
    thumbnail_url: Optional[str] = None


_service_singleton = None


def _get_service():
    global _service_singleton
    if _service_singleton is None:
        info = json.loads(settings.google_service_account_json)
        creds = Credentials.from_service_account_info(info, scopes=SCOPES)
        _service_singleton = build("drive", "v3", credentials=creds, cache_discovery=False)
    return _service_singleton


def list_folder_tree(folder_id: str) -> dict[str, list[PhotoMeta]]:
    """Walk the folder recursively. Returns {tag_path: [PhotoMeta, ...]}.

    tag_path is the relative subfolder path under folder_id, e.g.
    "candid/classroom". Root-level images use empty string "".
    Non-image files (videos, docs) are skipped.
    """
    service = _get_service()
    files_api = service.files()

    out: dict[str, list[PhotoMeta]] = {}

    def _walk(parent_id: str, prefix: str) -> None:
        items = _list_children(files_api, parent_id)
        for item in items:
            mime = item.get("mimeType", "")
            if mime == "application/vnd.google-apps.folder":
                child_prefix = f"{prefix}/{item['name']}" if prefix else item["name"]
                _walk(item["id"], child_prefix)
            elif mime.startswith("image/"):
                meta = PhotoMeta(
                    file_id=item["id"],
                    name=item["name"],
                    mime=mime,
                    tag=prefix,
                    size=int(item.get("size", 0)),
                    thumbnail_url=item.get("thumbnailLink"),
                )
                out.setdefault(prefix, []).append(meta)

    _walk(folder_id, "")
    return out


def _list_children(files_api, parent_id: str) -> list[dict]:
    """Page through all children of a folder."""
    items: list[dict] = []
    page_token = None
    while True:
        request = files_api.list(
            q=f"'{parent_id}' in parents and trashed = false",
            fields="nextPageToken, files(id, name, mimeType, parents, size, thumbnailLink)",
            pageSize=200,
            pageToken=page_token,
        )
        result = request.execute()
        items.extend(result.get("files", []))
        page_token = result.get("nextPageToken")
        if not page_token:
            break
    return items


def get_thumbnail_url(file_id: str) -> str:
    """Returns Drive thumbnail URL (small) for fast UI display."""
    return f"https://drive.google.com/thumbnail?id={file_id}&sz=w200"


async def download_photo(file_id: str, check_size: bool = False) -> bytes:
    """Download full-resolution photo bytes. Optionally pre-checks size."""
    service = _get_service()
    files_api = service.files()

    if check_size:
        meta = files_api.get(fileId=file_id, fields="size").execute()
        size = int(meta.get("size", 0))
        if size > MAX_PHOTO_BYTES:
            raise ValueError(
                f"Photo {file_id} is {size} bytes, exceeds 50MB Canva limit"
            )

    request = files_api.get_media(fileId=file_id)
    return await asyncio.to_thread(request.execute)


def get_photo_caption(meta: PhotoMeta) -> str:
    """Human-readable caption for use in Claude prompt.

    Examples:
      'candid/classroom: lesson1' -> 'Classroom candid (lesson1)'
      'students: student-01'      -> 'Student headshot (student-01)'
    """
    base_name = meta.name.rsplit(".", 1)[0]
    tag = meta.tag or "general"
    tag_label_map = {
        "logo": "School logo",
        "students": "Student headshot",
        "candid/classroom": "Classroom candid",
        "candid/playground": "Playground candid",
        "candid/activities": "Activities candid",
        "facility/building": "School building",
        "facility/classrooms": "Classroom facility",
        "facility/library": "Library facility",
        "leadership": "Leadership activity",
    }
    if tag in tag_label_map:
        label = tag_label_map[tag]
    elif tag.startswith("events/"):
        event_name = tag.split("/", 1)[1]
        label = f"Event photo ({event_name})"
    elif tag.startswith("achievements/"):
        ach_name = tag.split("/", 1)[1]
        label = f"Achievement photo ({ach_name})"
    elif tag.startswith("candid/"):
        label = f"Candid: {tag.split('/', 1)[1]}"
    else:
        label = tag
    return f"{label} ({base_name})"
