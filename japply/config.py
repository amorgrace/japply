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
    mail_from: str = ""  # the sender, when it isn't smtp_user
    reply_to: str = ""

    signups_per_visitor: int = 20  # a day. Phone networks put many people behind one address
    signups_per_day: int = 100  # everyone together

    check_hour: int = 8
    timezone: str = "Africa/Lagos"

    @property
    def can_send_email(self) -> bool:
        return bool(self.smtp_user and self.smtp_password)


settings = Settings()
