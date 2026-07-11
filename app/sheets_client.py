import json
from datetime import datetime

import gspread
from google.oauth2.service_account import Credentials

from app.config import settings

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]


def _get_worksheet():
    """Lazy-load gspread worksheet using service account credentials."""
    creds_dict = json.loads(settings.google_service_account_json)
    creds = Credentials.from_service_account_info(creds_dict, scopes=SCOPES)
    client = gspread.authorize(creds)
    return client.open_by_key(settings.google_sheet_id).sheet1


def append_lead(
    user_id: str,
    display_name: str,
    ref: str | None,
    status: str = "NEW",
) -> None:
    """Append a new lead row. Columns:
    Timestamp | LINE User ID | Display Name | Source Ad | Child Grade | Visit Day | Status | Notes
    """
    ws = _get_worksheet()
    ws.append_row([
        datetime.utcnow().isoformat(),
        user_id,
        display_name,
        ref or "",
        "",
        "",
        status,
        "",
    ])


def update_lead(
    user_id: str,
    grade: str,
    visit_day: str,
    status: str,
) -> None:
    """Update the most recent row for user_id with grade, visit day, status."""
    ws = _get_worksheet()
    cells = ws.findall(user_id)
    if not cells:
        return
    row = cells[-1].row
    ws.update(f"E{row}:G{row}", [[grade, visit_day, status]])
