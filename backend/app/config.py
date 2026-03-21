from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # Supabase
    supabase_url: str = ""
    supabase_anon_key: str = ""
    supabase_service_role_key: str = ""

    # Anthropic (AI audits + outreach copy)
    anthropic_api_key: str = ""

    # Resend — free email sending (resend.com, 3000 emails/month free)
    resend_api_key: str = ""
    email_from: str = "Hypnotiic <outreach@yourdomain.com>"

    # Your team emails — daily digest gets sent here
    max_email: str = ""
    kathya_email: str = ""

    # Apify — prospect discovery
    apify_api_key: str = ""

    # Meta / Instagram — for reading DM replies via webhook
    meta_app_secret: str = ""
    meta_verify_token: str = "hypnotiic_verify"

    # Booking link (free Calendly — just embedded in messages, no webhook needed)
    booking_link: str = "https://calendly.com/maxim1111on/mhm"

    # App
    secret_key: str = "change-me-in-production-min-32-chars"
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
