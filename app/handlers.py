from app import line_client, claude_client, conversation, sheets_client
from app.config import settings

WELCOME_MESSAGE = (
    "สวัสดีค่ะ ยินดีต้อนรับสู่โรงเรียนนอร์ธเกต 🌸\n"
    "ดิฉันเป็นผู้ช่วยฝ่ายรับสมัคร พร้อมตอบทุกคำถามนะคะ\n"
    "สนใจเรื่องอะไรก่อนดีคะ? เช่น หลักสูตร ค่าเทอม หรือเยี่ยมชมโรงเรียน"
)


async def handle_follow(user_id: str, ref: str | None, display_name: str) -> None:
    """Handle LINE 'follow' event (Add Friend). Log lead + send welcome push."""
    sheets_client.append_lead(
        user_id=user_id,
        display_name=display_name,
        ref=ref,
        status="NEW",
    )
    await line_client.push(
        user_id,
        WELCOME_MESSAGE,
        access_token=settings.line_channel_access_token,
    )


async def handle_message(
    user_id: str,
    reply_token: str,
    text: str,
    display_name: str,
) -> None:
    """Handle LINE 'message' event. Call Claude, reply, log, notify staff if booked."""
    history = conversation.get(user_id)
    result = await claude_client.get_response(
        system_prompt=settings.school_system_prompt,
        history=history,
        new_message=text,
    )
    conversation.append(user_id, text, result["reply"])
    await line_client.reply(
        reply_token,
        result["reply"],
        access_token=settings.line_channel_access_token,
    )

    status = result.get("status", "active")
    extracted = result.get("extracted", {})

    if status == "booked":
        grade = extracted.get("grade") or ""
        visit_day = extracted.get("visit_day") or ""
        sheets_client.update_lead(user_id, grade, visit_day, "HOT")
        staff_msg = (
            f"🎓 นัดเยี่ยมชมใหม่!\n"
            f"ผู้ปกครอง: {display_name}\n"
            f"ชั้นของเด็ก: {grade}\n"
            f"วันที่สะดวก: {visit_day}\n"
            f"LINE ID: {user_id}"
        )
        for staff_id in settings.staff_line_user_id_list:
            await line_client.push(
                staff_id,
                staff_msg,
                access_token=settings.line_channel_access_token,
            )
    elif status == "cold":
        sheets_client.update_lead(user_id, "", "", "COLD")
