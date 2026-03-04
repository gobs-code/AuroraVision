import logging
import re
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.models import User, CreditLog
from app.auth import hash_password, verify_password, create_access_token, get_current_user
from app.config import get_settings
from app.services.sms import send_sms_code, verify_code

logger = logging.getLogger("auth")
router = APIRouter(prefix="/api/auth", tags=["auth"])
settings = get_settings()


class RegisterRequest(BaseModel):
    phone: str
    password: str
    nickname: str = ""


class LoginRequest(BaseModel):
    phone: str
    password: str


class SendCodeRequest(BaseModel):
    phone: str


class SmsLoginRequest(BaseModel):
    phone: str
    code: str


class UserResponse(BaseModel):
    id: str
    phone: str
    nickname: str
    avatar: str
    credits: int

    class Config:
        from_attributes = True


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class MessageResponse(BaseModel):
    success: bool
    message: str


def _validate_phone(phone: str) -> bool:
    return bool(re.match(r"^1[3-9]\d{9}$", phone))


@router.post("/register", response_model=TokenResponse)
async def register(req: RegisterRequest, db: AsyncSession = Depends(get_db)):
    # Check if phone already exists
    result = await db.execute(select(User).where(User.phone == req.phone))
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="该手机号已注册")

    # Determine initial credits
    initial_credits = settings.ADMIN_CREDITS if req.phone == settings.ADMIN_PHONE else settings.DEFAULT_CREDITS

    user = User(
        phone=req.phone,
        password_hash=hash_password(req.password),
        nickname=req.nickname or f"用户{req.phone[-4:]}",
        credits=initial_credits,
    )
    db.add(user)
    await db.flush()  # 生成 user.id

    # Add credit log for initial credits
    credit_log = CreditLog(
        user_id=user.id,
        amount=initial_credits,
        reason="注册赠送积分",
    )
    db.add(credit_log)
    await db.commit()
    await db.refresh(user)

    token = create_access_token(user.id)
    return TokenResponse(access_token=token, user=UserResponse.model_validate(user))


@router.post("/login", response_model=TokenResponse)
async def login(req: LoginRequest, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.phone == req.phone))
    user = result.scalar_one_or_none()
    if not user or not verify_password(req.password, user.password_hash):
        raise HTTPException(status_code=401, detail="手机号或密码错误")

    token = create_access_token(user.id)
    return TokenResponse(access_token=token, user=UserResponse.model_validate(user))


@router.post("/send-code", response_model=MessageResponse)
async def send_code(req: SendCodeRequest):
    """Send SMS verification code to phone number."""
    if not _validate_phone(req.phone):
        raise HTTPException(status_code=400, detail="手机号格式不正确")

    success, message = await send_sms_code(req.phone)
    if not success:
        raise HTTPException(status_code=400, detail=message)
    return MessageResponse(success=True, message=message)


@router.post("/sms-login", response_model=TokenResponse)
async def sms_login(req: SmsLoginRequest, db: AsyncSession = Depends(get_db)):
    """Login (or auto-register) with SMS verification code."""
    if not _validate_phone(req.phone):
        raise HTTPException(status_code=400, detail="手机号格式不正确")

    # Verify the code
    valid, message = verify_code(req.phone, req.code)
    if not valid:
        raise HTTPException(status_code=400, detail=message)

    # Find or create user
    result = await db.execute(select(User).where(User.phone == req.phone))
    user = result.scalar_one_or_none()

    if not user:
        # Auto-register: create new user without password
        initial_credits = settings.ADMIN_CREDITS if req.phone == settings.ADMIN_PHONE else settings.DEFAULT_CREDITS
        user = User(
            phone=req.phone,
            password_hash="",  # No password for SMS-only users
            nickname=f"用户{req.phone[-4:]}",
            credits=initial_credits,
        )
        db.add(user)
        await db.flush()

        credit_log = CreditLog(
            user_id=user.id,
            amount=initial_credits,
            reason="注册赠送积分",
        )
        db.add(credit_log)
        await db.commit()
        await db.refresh(user)
        logger.info(f"[AUTH] New user auto-registered via SMS: {req.phone}")
    else:
        await db.commit()

    token = create_access_token(user.id)
    return TokenResponse(access_token=token, user=UserResponse.model_validate(user))


@router.get("/me", response_model=UserResponse)
async def get_me(user: User = Depends(get_current_user)):
    return UserResponse.model_validate(user)
