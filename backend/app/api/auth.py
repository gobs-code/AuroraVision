import os
import uuid
import logging
import re
import httpx
import aiofiles
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import JSONResponse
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


class ChangePasswordRequest(BaseModel):
    old_password: str
    new_password: str


class ChangePhoneRequest(BaseModel):
    new_phone: str
    code: str  # 新手机号的短信验证码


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


@router.post("/avatar")
async def upload_avatar(
    request: Request,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """上传头像并自动更新用户资料。

    小程序端通过 wx.uploadFile 发送 multipart/form-data，
    本接口接收文件后保存并更新用户 avatar 字段。
    """
    # 读取 Content-Type 获取 boundary
    raw_ct = ""
    for key, val in request.scope.get("headers", []):
        if key == b"content-type":
            raw_ct = val.decode("utf-8", errors="replace")
            break

    body = await request.body()
    if not body:
        raise HTTPException(status_code=400, detail="请求体为空")

    # 提取 boundary
    boundary = None
    if "boundary=" in raw_ct:
        boundary = raw_ct.split("boundary=")[-1].strip().strip('"')
    if not boundary and body.startswith(b"--"):
        end = body.find(b"\r\n")
        if end > 2:
            boundary = body[2:end].decode("utf-8", errors="replace")

    if not boundary:
        raise HTTPException(status_code=400, detail="无法解析上传数据")

    # 手动解析 multipart
    import re as _re
    sep = f"--{boundary}".encode()
    parts = body.split(sep)
    file_data, filename, file_ct = None, None, None

    for part in parts:
        part = part.strip(b"\r\n")
        if not part or part == b"--":
            continue
        header_end = part.find(b"\r\n\r\n")
        if header_end < 0:
            continue
        raw_headers = part[:header_end].decode("utf-8", errors="replace")
        data = part[header_end + 4:]
        if data.endswith(b"\r\n"):
            data = data[:-2]
        if 'name="file"' not in raw_headers:
            continue
        m = _re.search(r'filename="([^"]*)"', raw_headers)
        filename = m.group(1) if m else "avatar.jpg"
        ct_match = _re.search(r"Content-Type:\s*(\S+)", raw_headers, _re.IGNORECASE)
        file_ct = ct_match.group(1) if ct_match else "image/jpeg"
        file_data = data
        break

    if file_data is None:
        raise HTTPException(status_code=400, detail="未找到上传文件")

    allowed = {"image/jpeg", "image/png", "image/webp", "application/octet-stream"}
    if file_ct not in allowed:
        raise HTTPException(status_code=400, detail="仅支持 JPG/PNG/WebP 格式")

    if len(file_data) > settings.MAX_UPLOAD_SIZE:
        raise HTTPException(status_code=400, detail="文件大小不能超过 10MB")

    # 保存文件
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else "jpg"
    if ext not in {"jpg", "jpeg", "png", "webp"}:
        ext = "jpg"
    file_id = str(uuid.uuid4())
    save_name = f"{file_id}.{ext}"

    user_dir = os.path.join(settings.UPLOAD_DIR, user.id)
    os.makedirs(user_dir, exist_ok=True)
    filepath = os.path.join(user_dir, save_name)

    async with aiofiles.open(filepath, "wb") as f:
        await f.write(file_data)

    avatar_url = f"/api/files/{user.id}/{save_name}"

    # 更新用户头像
    user.avatar = avatar_url
    await db.commit()
    await db.refresh(user)

    return JSONResponse(content={"avatar_url": avatar_url})


# ═══════════════════════════════════════════
# 修改密码
# ═══════════════════════════════════════════
@router.put("/password", response_model=MessageResponse)
async def change_password(
    req: ChangePasswordRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """修改密码：需提供旧密码和新密码。"""
    if len(req.new_password) < 6:
        raise HTTPException(status_code=400, detail="新密码长度不能少于6位")
    if len(req.new_password) > 64:
        raise HTTPException(status_code=400, detail="新密码长度不能超过64位")

    # 如果用户是短信/微信登录注册的（无密码），允许直接设置密码
    if user.password_hash and user.password_hash != "":
        if not req.old_password:
            raise HTTPException(status_code=400, detail="请输入原密码")
        if not verify_password(req.old_password, user.password_hash):
            raise HTTPException(status_code=400, detail="原密码错误")

    user.password_hash = hash_password(req.new_password)
    await db.commit()
    logger.info(f"[AUTH] User {user.id} changed password")
    return MessageResponse(success=True, message="密码修改成功")


# ═══════════════════════════════════════════
# 更换手机号
# ═══════════════════════════════════════════
@router.put("/phone", response_model=MessageResponse)
async def change_phone(
    req: ChangePhoneRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """更换手机号：需提供新手机号和该手机号的短信验证码。"""
    if not _validate_phone(req.new_phone):
        raise HTTPException(status_code=400, detail="手机号格式不正确")

    if req.new_phone == user.phone:
        raise HTTPException(status_code=400, detail="新手机号与当前手机号相同")

    # 检查新手机号是否已被他人使用
    result = await db.execute(select(User).where(User.phone == req.new_phone))
    existing = result.scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=400, detail="该手机号已被其他账号绑定")

    # 验证短信验证码
    valid, message = verify_code(req.new_phone, req.code)
    if not valid:
        raise HTTPException(status_code=400, detail=message)

    old_phone = user.phone
    user.phone = req.new_phone
    await db.commit()
    logger.info(f"[AUTH] User {user.id} changed phone from {old_phone[:3]}**** to {req.new_phone[:3]}****")
    return MessageResponse(success=True, message="手机号更换成功")


# ═══════════════════════════════════════════
# 注销账号
# ═══════════════════════════════════════════
@router.delete("/me", response_model=MessageResponse)
async def delete_account(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """注销账号：永久删除用户数据。"""
    user_id = user.id
    logger.warning(f"[AUTH] User {user_id} ({user.phone[:3]}****) requested account deletion")

    # 删除用户相关积分记录
    from sqlalchemy import delete as sql_delete
    await db.execute(sql_delete(CreditLog).where(CreditLog.user_id == user_id))

    # 删除用户任务记录
    from app.models import Task
    await db.execute(sql_delete(Task).where(Task.user_id == user_id))

    # 删除用户
    await db.delete(user)
    await db.commit()

    # 尝试清理用户上传的文件
    user_upload_dir = os.path.join(settings.UPLOAD_DIR, user_id)
    if os.path.isdir(user_upload_dir):
        import shutil
        try:
            shutil.rmtree(user_upload_dir)
            logger.info(f"[AUTH] Deleted upload dir for user {user_id}")
        except Exception as e:
            logger.warning(f"[AUTH] Failed to delete upload dir: {e}")

    logger.info(f"[AUTH] Account {user_id} deleted successfully")
    return MessageResponse(success=True, message="账号已注销")
