import pytest
from unittest.mock import MagicMock, patch, AsyncMock

from scripts.creative_loop.drive import (
    list_folder_tree,
    get_thumbnail_url,
    download_photo,
    get_photo_caption,
    PhotoMeta,
)


def _drive_file(file_id, name, mime="image/jpeg", parents=None, size="100000"):
    return {
        "id": file_id,
        "name": name,
        "mimeType": mime,
        "parents": parents or [],
        "size": size,
        "thumbnailLink": f"https://drive.google.com/thumbnail?id={file_id}",
    }


def _folder(folder_id, name, parents=None):
    return _drive_file(folder_id, name, mime="application/vnd.google-apps.folder", parents=parents)


def _make_files_service(folder_responses: dict[str, list[dict]]):
    """folder_responses keyed by parent folder id -> list of files (folders or images)."""
    files_service = MagicMock()

    def list_call(q=None, fields=None, pageSize=None, pageToken=None, **kwargs):
        # extract parent id from q like: "'<id>' in parents and trashed = false"
        parent_id = q.split("'")[1]
        items = folder_responses.get(parent_id, [])
        execute = MagicMock(return_value={"files": items})
        result = MagicMock()
        result.execute = execute
        return result

    files_service.list = MagicMock(side_effect=list_call)
    return files_service


def test_list_folder_tree_groups_by_subfolder_path():
    folder_responses = {
        "ROOT": [
            _folder("F_LOGO", "logo", parents=["ROOT"]),
            _folder("F_CANDID", "candid", parents=["ROOT"]),
            _drive_file("loose_img", "stray.jpg", parents=["ROOT"]),  # root-level image
        ],
        "F_LOGO": [
            _drive_file("logo1", "logo-full.png", parents=["F_LOGO"]),
        ],
        "F_CANDID": [
            _folder("F_CLASSROOM", "classroom", parents=["F_CANDID"]),
        ],
        "F_CLASSROOM": [
            _drive_file("img_a", "lesson1.jpg", parents=["F_CLASSROOM"]),
            _drive_file("img_b", "lesson2.jpg", parents=["F_CLASSROOM"]),
        ],
    }
    files_service = _make_files_service(folder_responses)
    drive_service = MagicMock()
    drive_service.files = MagicMock(return_value=files_service)

    with patch("scripts.creative_loop.drive._get_service", return_value=drive_service):
        tree = list_folder_tree("ROOT")

    assert "logo" in tree
    assert "candid/classroom" in tree
    assert len(tree["logo"]) == 1
    assert len(tree["candid/classroom"]) == 2
    assert tree["logo"][0].file_id == "logo1"
    assert tree["candid/classroom"][0].name == "lesson1.jpg"
    # Root-level image should appear under empty tag (or "" key)
    assert "" in tree
    assert tree[""][0].file_id == "loose_img"


def test_list_folder_tree_skips_non_image_non_folder():
    folder_responses = {
        "ROOT": [
            _folder("F_X", "x", parents=["ROOT"]),
            _drive_file("vid1", "movie.mp4", mime="video/mp4", parents=["ROOT"]),
            _drive_file("doc1", "notes.docx", mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document", parents=["ROOT"]),
        ],
        "F_X": [],
    }
    files_service = _make_files_service(folder_responses)
    drive_service = MagicMock()
    drive_service.files = MagicMock(return_value=files_service)

    with patch("scripts.creative_loop.drive._get_service", return_value=drive_service):
        tree = list_folder_tree("ROOT")

    flat = [m for ms in tree.values() for m in ms]
    assert all(m.mime.startswith("image/") for m in flat)


def test_get_thumbnail_url_returns_drive_url():
    url = get_thumbnail_url("ABC123")
    assert "ABC123" in url
    assert url.startswith("https://")


@pytest.mark.asyncio
async def test_download_photo_returns_bytes():
    fake_bytes = b"\x89PNG\r\n\x1a\n" + b"x" * 100

    def _execute():
        return fake_bytes

    request = MagicMock()
    request.execute = _execute
    files_service = MagicMock()
    files_service.get_media = MagicMock(return_value=request)
    drive_service = MagicMock()
    drive_service.files = MagicMock(return_value=files_service)

    with patch("scripts.creative_loop.drive._get_service", return_value=drive_service):
        result = await download_photo("file123")
    assert result == fake_bytes


@pytest.mark.asyncio
async def test_download_photo_rejects_oversize():
    """Photos >50MB should raise before download."""
    request = MagicMock()
    files_service = MagicMock()
    files_service.get = MagicMock(return_value=MagicMock(execute=lambda: {"size": str(60 * 1024 * 1024)}))
    files_service.get_media = MagicMock(return_value=request)
    drive_service = MagicMock()
    drive_service.files = MagicMock(return_value=files_service)

    with patch("scripts.creative_loop.drive._get_service", return_value=drive_service):
        with pytest.raises(ValueError, match="50"):
            await download_photo("big_file", check_size=True)


def test_get_photo_caption_uses_filename_and_tag():
    meta = PhotoMeta(file_id="x", name="lesson1.jpg", mime="image/jpeg", tag="candid/classroom", size=100)
    caption = get_photo_caption(meta)
    assert "candid/classroom" in caption or "Classroom" in caption
    assert "lesson1" in caption
