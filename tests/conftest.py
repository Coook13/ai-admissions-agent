"""Test bootstrap.

`app.config.Settings` is instantiated eagerly at import time and requires several
fields. Populate them with harmless dummy values before any `app.*` module is
imported so the suite runs with no `.env` and no real credentials. Every external
call (Claude, LINE, Google, Canva) is mocked in the tests themselves.
"""

import os

os.environ.setdefault("LINE_CHANNEL_SECRET", "test_secret")
os.environ.setdefault("LINE_CHANNEL_ACCESS_TOKEN", "test_token")
os.environ.setdefault("ANTHROPIC_API_KEY", "test_key")
os.environ.setdefault("GOOGLE_SHEET_ID", "test_sheet_id")
os.environ.setdefault("GOOGLE_SERVICE_ACCOUNT_JSON", '{"type":"service_account"}')
os.environ.setdefault("STAFF_LINE_USER_IDS", "Ustaff1,Ustaff2")
os.environ.setdefault("SCHOOL_SYSTEM_PROMPT", "You are the admissions assistant.")
