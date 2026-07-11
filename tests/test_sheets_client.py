from unittest.mock import patch, MagicMock
from app.sheets_client import append_lead, update_lead


def test_append_lead_adds_row_with_correct_columns():
    mock_ws = MagicMock()
    with patch("app.sheets_client._get_worksheet", return_value=mock_ws):
        append_lead(
            user_id="Uxxxxxxxxx",
            display_name="ผู้ปกครอง",
            ref="fb-ad-001",
            status="NEW",
        )

    mock_ws.append_row.assert_called_once()
    row = mock_ws.append_row.call_args[0][0]
    assert len(row) == 8
    assert row[1] == "Uxxxxxxxxx"
    assert row[2] == "ผู้ปกครอง"
    assert row[3] == "fb-ad-001"
    assert row[6] == "NEW"


def test_append_lead_handles_missing_ref():
    mock_ws = MagicMock()
    with patch("app.sheets_client._get_worksheet", return_value=mock_ws):
        append_lead(
            user_id="Uxxxxxxxxx",
            display_name="Unknown",
            ref=None,
            status="NEW",
        )
    row = mock_ws.append_row.call_args[0][0]
    assert row[3] == ""


def test_update_lead_modifies_existing_row():
    mock_ws = MagicMock()
    mock_cell = MagicMock()
    mock_cell.row = 5
    mock_ws.findall.return_value = [mock_cell]

    with patch("app.sheets_client._get_worksheet", return_value=mock_ws):
        update_lead(
            user_id="Uxxxxxxxxx",
            grade="ป.3",
            visit_day="เสาร์",
            status="HOT",
        )

    mock_ws.findall.assert_called_once_with("Uxxxxxxxxx")
    mock_ws.update.assert_called_once()
    args = mock_ws.update.call_args
    assert args[0][0] == "E5:G5"
    assert args[0][1] == [["ป.3", "เสาร์", "HOT"]]


def test_update_lead_noop_when_user_not_found():
    mock_ws = MagicMock()
    mock_ws.findall.return_value = []
    with patch("app.sheets_client._get_worksheet", return_value=mock_ws):
        update_lead("Uxxxxxxxxx", "ป.3", "เสาร์", "HOT")
    mock_ws.update.assert_not_called()
