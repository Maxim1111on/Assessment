from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # Supabase
    supabase_url: str = ""
    supabase_anon_key: str = ""
    supabase_service_role_key: str = ""

    # Anthropic
    anthropic_api_key: str = ""

    # SendGrid
    sendgrid_api_key: str = ""
    sendgrid_from_email: str = "outreach@hypnotiic.com"
    sendgrid_from_name: str = "Hypnotiic"

    # Apify
    apify_api_key: str = ""

    # Twilio
    twilio_account_sid: str = ""
    twilio_auth_token: str = ""
    twilio_whatsapp_from: str = "whatsapp:+14155238886"
    twilio_max_whatsapp: str = ""
    twilio_kathya_whatsapp: str = ""

    # Meta / Instagram
    meta_app_id: str = ""
    meta_app_secret: str = ""
    meta_access_token: str = ""
    meta_verify_token: str = "hypnotiic_verify"
    meta_page_id: str = ""

    # Phantombuster
    phantombuster_api_key: str = ""
    phantombuster_agent_id_max: str = ""
    phantombuster_agent_id_kathya: str = ""

    # Calendly
    calendly_webhook_signing_key: str = ""
    calendly_api_key: str = ""
    calendly_link: str = "https://calendly.com/maxim1111on/mhm"

    # App
    secret_key: str = "change-me-in-production-32-chars-min"
    environment: str = "development"
    frontend_url: str = "http://localhost:5173"
    backend_url: str = "http://localhost:8000"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
