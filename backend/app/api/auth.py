import logging
import re
import httpx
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


class WxPhoneLoginRequest(BaseModel):
    code: str  # 微信 getPhoneNumber 返回的 code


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


@router.post("/wx-phone-login", response_model=TokenResponse)
async def wx_phone_login(req: WxPhoneLoginRequest, db: AsyncSession = Depends(get_db)):
    """微信小程序手机号快捷登录。

    流程（符合微信官方规范）：
    1. 小程序前端调用 getPhoneNumber，获取 code
    2. 后端用 code 调用微信 phonenumber.getPhoneNumber 接口，获取真实手机号
    3. 用手机号查找或创建用户，返回 JWT token
    """
    if not settings.WX_APPID or not settings.WX_APP_SECRET:
        raise HTTPException(status_code=500, detail="微信小程序未配置")

    # Step 1: 获取 access_token
    access_token = await _get_wx_access_token()

    # Step 2: 用 code 换取手机号
    phone = await _get_phone_by_code(access_token, req.code)
    if not phone:
        raise HTTPException(status_code=400, detail="获取手机号失败，请重试")

    logger.info(f"[AUTH] WeChat phone login: {phone[:3]}****{phone[-4:]}")

    # Step 3: 查找或创建用户（与 sms-login 逻辑一致）
    result = await db.execute(select(User).where(User.phone == phone))
    user = result.scalar_one_or_none()

    if not user:
        initial_credits = settings.ADMIN_CREDITS if phone == settings.ADMIN_PHONE else settings.DEFAULT_CREDITS
        user = User(
            phone=phone,
            password_hash="",
            nickname=f"用户{phone[-4:]}",
            credits=initial_credits,
        )
        db.add(user)
        await db.flush()

        credit_log = CreditLog(
            user_id=user.id,
            amount=initial_credits,
            reason="微信小程序注册赠送",
        )
        db.add(credit_log)
        await db.commit()
        await db.refresh(user)
        logger.info(f"[AUTH] New user auto-registered via WeChat: {phone}")
    else:
        await db.commit()

    token = create_access_token(user.id)
    return TokenResponse(access_token=token, user=UserResponse.model_validate(user))


async def _get_wx_access_token() -> str:
    """获取微信小程序 access_token（用于调用服务端 API）。

    生产环境应使用 Redis 缓存 access_token（有效期 2 小时），
    此处简化为每次请求获取。
    """
    url = "https://api.weixin.qq.com/cgi-bin/token"
    params = {
        "grant_type": "client_credential",
        "appid": settings.WX_APPID,
        "secret": settings.WX_APP_SECRET,
    }

    async with httpx.AsyncClient(timeout=10) as client:
        resp = await client.get(url, params=params)
        data = resp.json()

    if "access_token" not in data:
        logger.error(f"[AUTH] Failed to get wx access_token: {data}")
        raise HTTPException(status_code=500, detail="微信授权失败")

    return data["access_token"]


async def _get_phone_by_code(access_token: str, code: str) -> str:
    """用 getPhoneNumber 的 code 换取用户真实手机号。

    微信官方接口：phonenumber.getPhoneNumber
    https://developers.weixin.qq.com/miniprogram/dev/OpenApiDoc/user-info/phone-number/getPhoneNumber.html
    """
    url = f"https://api.weixin.qq.com/wxa/business/getuserphonenumber?access_token={access_token}"

    async with httpx.AsyncClient(timeout=10) as client:
        resp = await client.post(url, json={"code": code})
        data = resp.json()

    if data.get("errcode") != 0:
        logger.error(f"[AUTH] Failed to get phone number: {data}")
        return ""

    phone_info = data.get("phone_info", {})
    # purePhoneNumber 是不带国家码的手机号（如 13800138000）
    phone = phone_info.get("purePhoneNumber", "")
    if not phone:
        phone = phone_info.get("phoneNumber", "")

    return phone


@router.get("/me", response_model=UserResponse)
async def get_me(user: User = Depends(get_current_user)):
    return UserResponse.model_validate(user)


class UpdateProfileRequest(BaseModel):
    nickname: str | None = None
    avatar: str | None = None


@router.put("/me", response_model=UserResponse)
async def update_me(
    req: UpdateProfileRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """更新当前用户的昵称或头像。"""
    if req.nickname is not None:
        nickname = req.nickname.strip()
        if not nickname:
            raise HTTPException(status_code=400, detail="昵称不能为空")
        if len(nickname) > 50:
            raise HTTPException(status_code=400, detail="昵称不能超过50个字符")
        user.nickname = nickname

    if req.avatar is not None:
        user.avatar = req.avatar

    await db.commit()
    await db.refresh(user)
    return UserResponse.model_validate(user)
