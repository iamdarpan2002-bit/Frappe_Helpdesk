from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuration loaded from environment / .env file."""

    model_config = SettingsConfigDict(env_file=".env", env_prefix="", extra="ignore")

    # Frappe site, e.g. http://localhost:8000  or  https://helpdesk.example.com
    FRAPPE_URL: str = "http://localhost:8000"

    # API token auth: create a Frappe user, then generate a token from
    # User > API Access. Format sent as: Authorization: token <key>:<secret>
    FRAPPE_API_KEY: str = ""
    FRAPPE_API_SECRET: str = ""

    # Alternative: basic auth with a desk user's email/password
    FRAPPE_USER: str = ""
    FRAPPE_PASSWORD: str = ""

    # Frappe "Contact"/"HD Ticket" doctype names (defaults for Helpdesk app)
    TICKET_DOCTYPE: str = "HD Ticket"
    COMMENT_DOCTYPE: str = "Comment"

    API_PORT: int = 8001


@lru_cache
def get_settings() -> Settings:
    return Settings()
