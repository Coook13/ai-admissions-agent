"""Template metadata registry.

Each template defines: photo slots (required count, tag filter, Canva element ID),
text slots (max chars, default value, Canva element ID), and form fields the user
fills in the web UI.

Element IDs are filled AFTER you build each template in Canva by running:
  python -m scripts.creative_loop.introspect_template <CANVA_TEMPLATE_ID>

Then paste the printed element IDs into the `element_id` fields below.
"""

from typing import TypedDict


class PhotoSlot(TypedDict):
    name: str
    tag_filter: str           # filter Drive photos by tag prefix (e.g. "students")
    element_id: str | None    # Canva element ID — filled after template build
    required: bool


class TextSlot(TypedDict):
    name: str
    max_chars: int
    element_id: str | None
    default: str


class FormField(TypedDict):
    key: str                  # corresponds to a text_slot name (or factual data)
    label: str
    default: str
    placeholder: str


class TemplateMeta(TypedDict):
    name: str
    use_case: str
    leadership_angle: str
    canva_template_env_key: str   # JSON key in CANVA_TEMPLATE_IDS env var
    photo_slots: list[PhotoSlot]
    text_slots: list[TextSlot]
    form_fields: list[FormField]


TEMPLATES: dict[str, TemplateMeta] = {
    "achievement_grid": {
        "name": "Achievement Grid",
        "use_case": "Announce 5-15 students admitted to top secondary schools or scholarships",
        "leadership_angle": "Frame as 'self-leaders making their own future'. Subtitle emphasises student leadership, not just high grades.",
        "canva_template_env_key": "achievement_grid",
        "photo_slots": [
            {"name": f"student_{i}_photo", "tag_filter": "students", "element_id": None, "required": i <= 6}
            for i in range(1, 9)
        ],
        "text_slots": [
            {"name": "title", "max_chars": 30, "element_id": None, "default": "ขอแสดงความยินดี"},
            {"name": "subtitle", "max_chars": 80, "element_id": None, "default": ""},
            {"name": "year", "max_chars": 10, "element_id": None, "default": "2569"},
            *[{"name": f"student_{i}_name", "max_chars": 40, "element_id": None, "default": ""} for i in range(1, 9)],
            *[{"name": f"student_{i}_school", "max_chars": 50, "element_id": None, "default": ""} for i in range(1, 9)],
        ],
        "form_fields": [
            {"key": "year", "label": "Academic year (พ.ศ.)", "default": "2569", "placeholder": "2569"},
            {"key": "context", "label": "Context (e.g. 'admitted to secondary school')", "default": "ผ่านการคัดเลือกเข้าศึกษาต่อระดับชั้นมัธยมศึกษา", "placeholder": ""},
        ],
    },
    "single_spotlight": {
        "name": "Single Student Spotlight",
        "use_case": "Spotlight one student admitted to a notable institution",
        "leadership_angle": "Subtitle highlights a leadership trait or personal-development milestone.",
        "canva_template_env_key": "single_spotlight",
        "photo_slots": [
            {"name": "student_photo", "tag_filter": "students", "element_id": None, "required": True},
        ],
        "text_slots": [
            {"name": "title", "max_chars": 30, "element_id": None, "default": "ขอแสดงความยินดี"},
            {"name": "student_name", "max_chars": 50, "element_id": None, "default": ""},
            {"name": "receiving_school", "max_chars": 80, "element_id": None, "default": ""},
            {"name": "program", "max_chars": 60, "element_id": None, "default": ""},
            {"name": "year", "max_chars": 10, "element_id": None, "default": "2569"},
            {"name": "leadership_trait", "max_chars": 60, "element_id": None, "default": ""},
        ],
        "form_fields": [
            {"key": "student_name", "label": "Student name (Thai)", "default": "", "placeholder": "เด็กหญิง..."},
            {"key": "receiving_school", "label": "Receiving school", "default": "", "placeholder": "โรงเรียน..."},
            {"key": "program", "label": "Program / track (optional)", "default": "", "placeholder": "ห้องเรียนพิเศษ..."},
            {"key": "year", "label": "Year (พ.ศ.)", "default": "2569", "placeholder": ""},
        ],
    },
    "event_invitation": {
        "name": "Event Invitation",
        "use_case": "Open House, sports day, parents meeting, robotics demo",
        "leadership_angle": "Mention leadership / personal-development content shown at the event when relevant.",
        "canva_template_env_key": "event_invitation",
        "photo_slots": [
            {"name": "photo_1", "tag_filter": "candid", "element_id": None, "required": True},
            {"name": "photo_2", "tag_filter": "candid", "element_id": None, "required": False},
        ],
        "text_slots": [
            {"name": "event_title", "max_chars": 40, "element_id": None, "default": ""},
            {"name": "date", "max_chars": 30, "element_id": None, "default": ""},
            {"name": "time", "max_chars": 20, "element_id": None, "default": ""},
            {"name": "location", "max_chars": 60, "element_id": None, "default": "โรงเรียนนอร์ธเกต"},
            {"name": "capacity", "max_chars": 30, "element_id": None, "default": ""},
            {"name": "activities", "max_chars": 200, "element_id": None, "default": ""},
            {"name": "cta_text", "max_chars": 30, "element_id": None, "default": "ส่ง LINE หาเรา"},
        ],
        "form_fields": [
            {"key": "event_title", "label": "Event name (Thai)", "default": "เปิดบ้านนอร์ธเกต", "placeholder": ""},
            {"key": "date", "label": "Date (Thai)", "default": "", "placeholder": "15 พฤษภาคม 2569"},
            {"key": "time", "label": "Time", "default": "", "placeholder": "09:00–12:00 น."},
            {"key": "location", "label": "Location", "default": "โรงเรียนนอร์ธเกต", "placeholder": ""},
            {"key": "capacity", "label": "Capacity", "default": "", "placeholder": "30 ครอบครัว"},
            {"key": "activities", "label": "Activities (comma-separated)", "default": "", "placeholder": "ทัวร์โรงเรียน, พบคุณครู, กิจกรรมเด็ก"},
        ],
    },
    "activity_showcase": {
        "name": "Activity Showcase",
        "use_case": "Ongoing daily content (classroom moments, sports, robotics, leadership activities)",
        "leadership_angle": "Caption frames the activity through a leadership / personal-development lens when natural.",
        "canva_template_env_key": "activity_showcase",
        "photo_slots": [
            {"name": "photo_1", "tag_filter": "candid", "element_id": None, "required": True},
            {"name": "photo_2", "tag_filter": "candid", "element_id": None, "required": True},
            {"name": "photo_3", "tag_filter": "candid", "element_id": None, "required": True},
        ],
        "text_slots": [
            {"name": "caption", "max_chars": 120, "element_id": None, "default": ""},
            {"name": "hashtag", "max_chars": 80, "element_id": None, "default": "#NorthgateSchool #StudentLeadership"},
        ],
        "form_fields": [
            {"key": "activity_topic", "label": "Activity topic (Thai or English)", "default": "", "placeholder": "Robotics workshop"},
        ],
    },
}


def get_template(template_id: str) -> TemplateMeta:
    if template_id not in TEMPLATES:
        raise KeyError(f"Unknown template: {template_id}. Known: {list(TEMPLATES)}")
    return TEMPLATES[template_id]


def required_photo_count(template_id: str) -> int:
    return sum(1 for s in TEMPLATES[template_id]["photo_slots"] if s["required"])


def text_slot_names(template_id: str) -> list[str]:
    return [s["name"] for s in TEMPLATES[template_id]["text_slots"]]
