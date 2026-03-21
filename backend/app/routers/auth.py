from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from supabase import Client
from app.dependencies import get_supabase

router = APIRouter(prefix="/auth", tags=["auth"])


class LoginRequest(BaseModel):
    email: str
    password: str


class LoginResponse(BaseModel):
    access_token: str
    user_id: str
    email: str
    role: str
    board_owner: str | None


@router.post("/login", response_model=LoginResponse)
async def login(body: LoginRequest, supabase: Client = Depends(get_supabase)):
    try:
        response = supabase.auth.sign_in_with_password(
            {"email": body.email, "password": body.password}
        )
        if not response.session:
            raise HTTPException(status_code=401, detail="Invalid credentials")

        # Fetch profile
        profile = supabase.table("profiles").select("*").eq("id", response.user.id).single().execute()
        profile_data = profile.data or {}

        return LoginResponse(
            access_token=response.session.access_token,
            user_id=response.user.id,
            email=response.user.email,
            role=profile_data.get("role", "user"),
            board_owner=profile_data.get("board_owner"),
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=401, detail="Invalid credentials")


@router.post("/logout")
async def logout(supabase: Client = Depends(get_supabase)):
    supabase.auth.sign_out()
    return {"message": "Logged out"}
