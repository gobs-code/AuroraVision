"""Quick test script to verify SMS sending works.
Run inside the container: python test_sms.py 13800138000
"""
import sys
import json
import os

# Verify env vars are set
ak_id = os.environ.get("ALIYUN_ACCESS_KEY_ID", "")
ak_secret = os.environ.get("ALIYUN_ACCESS_KEY_SECRET", "")
print(f"ALIYUN_ACCESS_KEY_ID: {'SET (' + ak_id[:8] + '...)' if ak_id else 'NOT SET ❌'}")
print(f"ALIYUN_ACCESS_KEY_SECRET: {'SET (' + ak_secret[:4] + '...)' if ak_secret else 'NOT SET ❌'}")

if not ak_id or not ak_secret:
    print("\n❌ 环境变量未设置！请检查 .env 和 docker-compose.yml")
    sys.exit(1)

# Try importing SDK
try:
    from alibabacloud_dysmsapi20170525.client import Client as DysmsapiClient
    from alibabacloud_dysmsapi20170525 import models as dysmsapi_models
    from alibabacloud_tea_openapi import models as open_api_models
    print("✅ alibabacloud SDK imported successfully")
except ImportError as e:
    print(f"❌ SDK import failed: {e}")
    print("Run: pip install alibabacloud_dysmsapi20170525 alibabacloud_tea_openapi")
    sys.exit(1)

# Test sending
phone = sys.argv[1] if len(sys.argv) > 1 else "13800138000"
print(f"\nSending test SMS to: {phone}")

config = open_api_models.Config(
    access_key_id=ak_id,
    access_key_secret=ak_secret,
)
config.endpoint = "dysmsapi.aliyuncs.com"
client = DysmsapiClient(config)

request = dysmsapi_models.SendSmsRequest(
    phone_numbers=phone,
    sign_name="杭州巨量星耀信息科技",
    template_code="SMS_501925917",
    template_param=json.dumps({"code": "123456"}),
)

try:
    response = client.send_sms(request)
    print(f"\nResponse code: {response.body.code}")
    print(f"Response message: {response.body.message}")
    print(f"BizId: {response.body.biz_id}")
    if response.body.code == "OK":
        print("✅ SMS sent successfully!")
    else:
        print(f"❌ SMS failed: {response.body.code} - {response.body.message}")
except Exception as e:
    print(f"❌ Exception: {e}")
    import traceback
    traceback.print_exc()
