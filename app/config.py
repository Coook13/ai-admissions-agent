import json

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    line_channel_secret: str
    line_channel_access_token: str
    anthropic_api_key: str
    google_sheet_id: str
    google_service_account_json: str
    staff_line_user_ids: str
    school_system_prompt: str

    # Creative loop
    canva_api_token: str = ""
    canva_template_ids: str = "{}"  # JSON: {"event_invitation": "DAxxxx", ...}
    drive_photo_folder_id: str = ""
    claude_model: str = "claude-sonnet-4-6"

    model_config = SettingsConfigDict(env_file=".env", case_sensitive=False, extra="ignore")

    @property
    def staff_line_user_id_list(self) -> list[str]:
        return [uid.strip() for uid in self.staff_line_user_ids.split(",") if uid.strip()]

    @property
    def canva_template_id_map(self) -> dict[str, str]:
        return json.loads(self.canva_template_ids or "{}")


settings = Settings()
