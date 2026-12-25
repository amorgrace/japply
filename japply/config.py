from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")

    database_url: str = f"sqlite:///{ROOT / 'japply.db'}"
    school_list: Path = ROOT / "data" / "italy_call_pages.json"
    subject_list: Path = ROOT / "data" / "subjects.json"
    course_list: Path = ROOT / "data" / "italy_courses.json"
    output_dir: Path = ROOT / "output"
    website_url: str = "http://localhost:3000"  # where links in emails point

    alert_email: str = ""
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""

    check_hour: int = 8
    timezone: str = "Africa/Lagos"

    @property
    def can_send_email(self) -> bool:
        return bool(self.smtp_user and self.smtp_password)


settings = Settings()
