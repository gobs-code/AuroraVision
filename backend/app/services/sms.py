"""Alibaba Cloud SMS service for sending verification codes."""
import json
import logging
import random
import asyncio
from alibabacloud_dysmsapi20170525.client import Client as DysmsapiClient
from alibabacloud_dysmsapi20170525 import models as dysmsapi_models
from alibabacloud_tea_openapi import models as open_api_models
from app.config import get_settings

logger = logging.getLogger("sms")
settings = get_settings()

# In-memory code store: {phone: {"code": "123456", "expires": timestamp}}
import time
_code_store: dict[str, dict] = {}

CODE_EXPIRY = 300  # 5 minutes
CODE_LENGTH = 6
SEND_INTERVAL = 60  # min seconds between sends to same phone


def _create_client() -> DysmsapiClient:
    config = open_api_models.Config(
        access_key_id=settings.ALIYUN_ACCESS_KEY_ID,
        access_key_secret=settings.ALIYUN_ACCESS_KEY_SECRET,
    )
    config.endpoint = "dysmsapi.aliyuncs.com"
    return DysmsapiClient(config)


def generate_code() -> str:
    return str(random.randint(100000, 999999))


async def send_sms_code(phone: str) -> tuple[bool, str]:
    """Send SMS verification code. Returns (success, message)."""
    now = time.time()

    # Rate limit: 60s between sends
    if phone in _code_store:
        last_sent = _code_store[phone].get("sent_at", 0)
        if now - last_sent < SEND_INTERVAL:
            remaining = int(SEND_INTERVAL - (now - last_sent))
            return False, f"发送过于频繁，请{remaining}秒后重试"

    code = generate_code()

    try:
        client = _create_client()
        request = dysmsapi_models.SendSmsRequest(
            phone_numbers=phone,
            sign_name=settings.SMS_SIGN_NAME,
            template_code=settings.SMS_TEMPLATE_CODE,
            template_param=json.dumps({"code": code}),
        )

        response = await asyncio.to_thread(client.send_sms, request)

        if response.body.code == "OK":
            _code_store[phone] = {
                "code": code,
                "expires": now + CODE_EXPIRY,
                "sent_at": now,
            }
            logger.info(f"[SMS] Code sent to {phone[:3]}****{phone[-4:]}")
            return True, "验证码已发送"
        else:
            logger.error(f"[SMS] Send failed: code={response.body.code}, msg={response.body.message}")
            return False, f"短信发送失败：{response.body.message}"

    except Exception as e:
        logger.error(f"[SMS] Error sending to {phone}: {e}")
        # In debug mode, store code anyway for testing
        if settings.DEBUG:
            _code_store[phone] = {
                "code": code,
                "expires": now + CODE_EXPIRY,
                "sent_at": now,
            }
            logger.warning(f"[SMS] DEBUG MODE - code for {phone}: {code}")
            return True, f"验证码已发送（调试模式：{code}）"
        return False, "短信发送失败，请稍后重试"


def verify_code(phone: str, code: str) -> tuple[bool, str]:
    """Verify SMS code. Returns (valid, message)."""
    now = time.time()

    if phone not in _code_store:
        return False, "请先获取验证码"

    stored = _code_store[phone]

    if now > stored["expires"]:
        del _code_store[phone]
        return False, "验证码已过期，请重新获取"

    if stored["code"] != code:
        return False, "验证码错误"

    # Code is valid, remove it (one-time use)
    del _code_store[phone]
    return True, "验证通过"
