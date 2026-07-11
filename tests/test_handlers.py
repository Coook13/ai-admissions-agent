import pytest
from unittest.mock import AsyncMock, patch
from app.handlers import handle_follow, handle_message


@pytest.mark.asyncio
async def test_handle_follow_appends_lead_and_sends_welcome():
    with patch("app.handlers.sheets_client.append_lead") as mock_append, \
         patch("app.handlers.line_client.push", new_callable=AsyncMock) as mock_push, \
         patch("app.handlers.settings") as mock_settings:

        mock_settings.line_channel_access_token = "test_token"

        await handle_follow(
            user_id="Uxxxxxxxxx",
            ref="fb-ad-001",
            display_name="ผู้ปกครอง",
        )

        mock_append.assert_called_once_with(
            user_id="Uxxxxxxxxx",
            display_name="ผู้ปกครอง",
            ref="fb-ad-001",
            status="NEW",
        )
        mock_push.assert_called_once()
        args = mock_push.call_args
        assert args[0][0] == "Uxxxxxxxxx"
        assert "สวัสดี" in args[0][1]


@pytest.mark.asyncio
async def test_handle_message_active_replies_to_parent():
    with patch("app.handlers.conversation") as mock_conv, \
         patch("app.handlers.claude_client.get_response", new_callable=AsyncMock) as mock_claude, \
         patch("app.handlers.line_client.reply", new_callable=AsyncMock) as mock_reply, \
         patch("app.handlers.sheets_client") as mock_sheets, \
         patch("app.handlers.line_client.push", new_callable=AsyncMock) as mock_push, \
         patch("app.handlers.settings") as mock_settings:

        mock_settings.line_channel_access_token = "test_token"
        mock_settings.school_system_prompt = "system"
        mock_settings.staff_line_user_id_list = ["Ustaff1"]
        mock_conv.get.return_value = []
        mock_claude.return_value = {
            "reply": "ค่าเทอมประมาณ 50,000 บาทค่ะ",
            "status": "active",
            "extracted": {"grade": None, "visit_day": None},
        }

        await handle_message(
            user_id="Uparent",
            reply_token="token123",
            text="ค่าเทอมเท่าไหร่",
            display_name="ผู้ปกครอง",
        )

        mock_reply.assert_called_once_with(
            "token123", "ค่าเทอมประมาณ 50,000 บาทค่ะ", access_token="test_token"
        )
        mock_conv.append.assert_called_once_with(
            "Uparent", "ค่าเทอมเท่าไหร่", "ค่าเทอมประมาณ 50,000 บาทค่ะ"
        )
        mock_sheets.update_lead.assert_not_called()
        mock_push.assert_not_called()


@pytest.mark.asyncio
async def test_handle_message_booked_notifies_staff_and_updates_sheet():
    with patch("app.handlers.conversation") as mock_conv, \
         patch("app.handlers.claude_client.get_response", new_callable=AsyncMock) as mock_claude, \
         patch("app.handlers.line_client.reply", new_callable=AsyncMock), \
         patch("app.handlers.sheets_client") as mock_sheets, \
         patch("app.handlers.line_client.push", new_callable=AsyncMock) as mock_push, \
         patch("app.handlers.settings") as mock_settings:

        mock_settings.line_channel_access_token = "test_token"
        mock_settings.school_system_prompt = "system"
        mock_settings.staff_line_user_id_list = ["Ustaff1", "Ustaff2"]
        mock_conv.get.return_value = []
        mock_claude.return_value = {
            "reply": "เรียบร้อยค่ะ",
            "status": "booked",
            "extracted": {"grade": "ป.3", "visit_day": "เสาร์"},
        }

        await handle_message(
            user_id="Uparent",
            reply_token="tok",
            text="เสาร์นี้เลย",
            display_name="ผู้ปกครอง",
        )

        mock_sheets.update_lead.assert_called_once_with(
            "Uparent", "ป.3", "เสาร์", "HOT"
        )
        assert mock_push.call_count == 2
        staff_ids_called = [call.args[0] for call in mock_push.call_args_list]
        assert set(staff_ids_called) == {"Ustaff1", "Ustaff2"}


@pytest.mark.asyncio
async def test_handle_message_cold_updates_status_only():
    with patch("app.handlers.conversation") as mock_conv, \
         patch("app.handlers.claude_client.get_response", new_callable=AsyncMock) as mock_claude, \
         patch("app.handlers.line_client.reply", new_callable=AsyncMock), \
         patch("app.handlers.sheets_client") as mock_sheets, \
         patch("app.handlers.line_client.push", new_callable=AsyncMock) as mock_push, \
         patch("app.handlers.settings") as mock_settings:

        mock_settings.line_channel_access_token = "test_token"
        mock_settings.school_system_prompt = "system"
        mock_settings.staff_line_user_id_list = ["Ustaff1"]
        mock_conv.get.return_value = []
        mock_claude.return_value = {
            "reply": "ขอบคุณค่ะ",
            "status": "cold",
            "extracted": {"grade": None, "visit_day": None},
        }

        await handle_message("Uparent", "tok", "ไม่สนใจค่ะ", "ผู้ปกครอง")

        mock_sheets.update_lead.assert_called_once_with("Uparent", "", "", "COLD")
        mock_push.assert_not_called()
