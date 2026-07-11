import pytest

from scripts.creative_loop.templates_registry import (
    TEMPLATES,
    get_template,
    required_photo_count,
    text_slot_names,
)


def test_all_four_templates_present():
    assert set(TEMPLATES) == {
        "achievement_grid",
        "single_spotlight",
        "event_invitation",
        "activity_showcase",
    }


@pytest.mark.parametrize("tid", list(TEMPLATES))
def test_each_template_has_required_keys(tid):
    t = TEMPLATES[tid]
    for key in ("name", "use_case", "leadership_angle", "canva_template_env_key", "photo_slots", "text_slots", "form_fields"):
        assert key in t, f"{tid} missing {key}"
    assert isinstance(t["photo_slots"], list)
    assert isinstance(t["text_slots"], list)
    assert len(t["photo_slots"]) >= 1
    assert len(t["text_slots"]) >= 1


@pytest.mark.parametrize("tid", list(TEMPLATES))
def test_photo_slots_have_required_subkeys(tid):
    for slot in TEMPLATES[tid]["photo_slots"]:
        assert "name" in slot
        assert "tag_filter" in slot
        assert "element_id" in slot
        assert "required" in slot


@pytest.mark.parametrize("tid", list(TEMPLATES))
def test_text_slots_have_max_chars(tid):
    for slot in TEMPLATES[tid]["text_slots"]:
        assert "name" in slot
        assert "max_chars" in slot
        assert slot["max_chars"] > 0


def test_required_photo_count():
    # Event invitation requires 1 (photo_2 optional), spotlight requires 1, etc.
    assert required_photo_count("event_invitation") == 1
    assert required_photo_count("single_spotlight") == 1
    assert required_photo_count("activity_showcase") == 3


def test_text_slot_names_match():
    names = text_slot_names("event_invitation")
    assert "event_title" in names
    assert "date" in names
    assert "cta_text" in names


def test_get_template_raises_on_unknown():
    with pytest.raises(KeyError):
        get_template("nonexistent")
