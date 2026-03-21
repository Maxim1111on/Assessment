from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from supabase import create_client, Client
from app.config import get_settings
import hashlib
import hmac

settings = get_settings()
security = HTTPBearer()


def get_supabase() -> Client:
    return create_client(settings.supabase_url, settings.supabase_anon_key)


def get_supabase_admin() -> Client:
    """Service role client — bypasses RLS for background jobs."""
    return create_client(settings.supabase_url, settings.supabase_service_role_key)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    supabase: Client = Depends(get_supabase),
):
    token = credentials.credentials
    try:
        response = supabase.auth.get_user(token)
        if not response or not response.user:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
        return response.user
    except Exception:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")


def verify_sendgrid_webhook(payload: bytes, signature: str) -> bool:
    """Verify SendGrid event webhook signature."""
    key = settings.sendgrid_api_key.encode()
    expected = hmac.new(key, payload, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature or "")


def verify_meta_webhook(payload: bytes, signature: str) -> bool:
    """Verify Meta webhook X-Hub-Signature-256."""
    key = settings.meta_app_secret.encode()
    expected = "sha256=" + hmac.new(key, payload, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature or "")


def verify_calendly_webhook(payload: bytes, signature: str) -> bool:
    """Verify Calendly webhook signature."""
    key = settings.calendly_webhook_signing_key.encode()
    expected = hmac.new(key, payload, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature or "")
