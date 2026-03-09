#!/usr/bin/env python3
"""
调试脚本2：尝试用 yt-dlp 和其他方法提取抖音商城商品视频。
"""
import asyncio
import subprocess
import json
import re
import httpx
from urllib.parse import urlparse, parse_qs, unquote

SHORT_URL = "https://v.douyin.com/ZJdNPkn-Rew/"
PRODUCT_ID = "3798839689427943470"

UA_MOBILE = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15"
UA_DESKTOP = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0"
UA_DOUYIN_APP = "com.ss.android.ugc.aweme/290100 (Linux; U; Android 14; zh_CN; Pixel 8)"


def try_ytdlp(url, label):
    """用 yt-dlp 尝试提取视频信息"""
    print(f"\n{'='*60}")
    print(f"yt-dlp: {label}")
    print(f"URL: {url[:150]}")
    try:
        result = subprocess.run(
            ["yt-dlp", "--dump-json", "--no-download", url],
            capture_output=True, text=True, timeout=30
        )
        if result.returncode == 0 and result.stdout.strip():
            data = json.loads(result.stdout)
            print(f"✅ SUCCESS! Title: {data.get('title', 'N/A')}")
            print(f"  URL: {data.get('url', 'N/A')[:200]}")
            print(f"  Duration: {data.get('duration', 'N/A')}s")
            print(f"  Format: {data.get('format', 'N/A')}")
            return True
        else:
            stderr = result.stderr[:500] if result.stderr else "No stderr"
            print(f"❌ Failed: {stderr}")
            return False
    except subprocess.TimeoutExpired:
        print("❌ Timeout (30s)")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


async def try_douyin_product_api_v2(product_id):
    """尝试用不同的API路径和参数获取商品视频"""
    print(f"\n{'='*60}")
    print("尝试抖音商品API v2 (各种路径)")

    endpoints = [
        # H5 API
        f"https://haohuo.jinritemai.com/views/product/item2?id={product_id}",
        # 不同的 host
        f"https://ec.snssdk.com/product/detail?id={product_id}",
        # 移动端商品详情
        f"https://haohuo.snssdk.com/views/product/item2?id={product_id}",
        # 尝试带 from 参数
        f"https://haohuo.jinritemai.com/views/product/item2?id={product_id}&from=share",
        # 尝试 ecommerce detail
        f"https://haohuo.jinritemai.com/ecommerce/trade/detail/index.html?id={product_id}",
    ]

    async with httpx.AsyncClient(timeout=20, follow_redirects=True) as client:
        for url in endpoints:
            print(f"\n  URL: {url[:120]}")
            try:
                resp = await client.get(url, headers={
                    "User-Agent": UA_MOBILE,
                    "Referer": "https://www.douyin.com/",
                    "Cookie": ""
                })
                html = resp.text
                print(f"  Status: {resp.status_code}, Length: {len(html)}")

                # 搜索所有 script 标签中的数据
                scripts = re.findall(r'<script[^>]*>(.*?)</script>', html, re.DOTALL)
                for i, script in enumerate(scripts):
                    if len(script) > 100:
                        # 搜索视频相关URL
                        video_urls = re.findall(r'https?://[^\s"\'\\]+(?:\.mp4|video|vod|play)[^\s"\'\\]*', script)
                        if video_urls:
                            print(f"  Script[{i}] contains video URLs:")
                            for vu in video_urls[:5]:
                                print(f"    -> {vu[:200]}")

                        # 搜索 JSON 数据中的 video 字段
                        if 'video' in script.lower():
                            print(f"  Script[{i}] mentions 'video' (len={len(script)})")
                            # 尝试提取 JSON 块
                            json_matches = re.findall(r'\{[^{}]{50,}\}', script)
                            for jm in json_matches[:3]:
                                if 'video' in jm.lower():
                                    print(f"    JSON fragment: {jm[:300]}")

                # 搜索 video 标签
                video_tags = re.findall(r'<video[^>]*>.*?</video>', html, re.DOTALL)
                if video_tags:
                    print(f"  Found {len(video_tags)} <video> tags!")
                    for vt in video_tags:
                        print(f"    -> {vt[:300]}")

                # source 标签
                source_tags = re.findall(r'<source[^>]+src=["\']([^"\']+)["\']', html)
                if source_tags:
                    print(f"  Found <source> tags: {source_tags}")

            except Exception as e:
                print(f"  Error: {e}")


async def try_douyin_search_product_video(product_id):
    """
    抖音商品视频通常有一个对应的 aweme(视频)。
    尝试用商品ID反查关联视频。
    """
    print(f"\n{'='*60}")
    print("尝试用商品ID反查关联视频")

    # 抖音电商的商品视频API
    apis = [
        # 精选联盟商品详情（包含视频信息）
        {
            "name": "抖音电商OpenAPI(商品详情)",
            "url": f"https://openapi-fxg.jinritemai.com/product/detail?product_id={product_id}",
            "headers": {"User-Agent": UA_DESKTOP}
        },
        # 抖音分享页面API
        {
            "name": "抖音SSR数据(商品分享)",
            "url": f"https://www.douyin.com/aweme/v1/web/product/detail/?product_id={product_id}",
            "headers": {
                "User-Agent": UA_DESKTOP,
                "Referer": "https://www.douyin.com/",
            }
        },
        # 商品渲染视频
        {
            "name": "商品渲染render",
            "url": f"https://ec.snssdk.com/product/ajaxstapower?id={product_id}&from=share",
            "headers": {"User-Agent": UA_DOUYIN_APP}
        },
        # 尝试获取商品的推广视频列表
        {
            "name": "商品推广视频列表",
            "url": f"https://buyin.jinritemai.com/api/product/videoList?product_id={product_id}",
            "headers": {"User-Agent": UA_DESKTOP, "Referer": "https://buyin.jinritemai.com/"}
        },
        # 抖音创作服务平台API
        {
            "name": "创作服务平台商品",
            "url": f"https://creator.douyin.com/aweme/v1/creator/ecommerce/product/detail/?product_id={product_id}",
            "headers": {"User-Agent": UA_DESKTOP, "Referer": "https://creator.douyin.com/"}
        },
    ]

    async with httpx.AsyncClient(timeout=15, follow_redirects=True) as client:
        for api in apis:
            print(f"\n  {api['name']}: {api['url'][:120]}")
            try:
                resp = await client.get(api['url'], headers=api['headers'])
                print(f"  Status: {resp.status_code}, CT: {resp.headers.get('content-type','?')[:50]}, Len: {len(resp.text)}")
                text = resp.text[:2000]

                if 'json' in resp.headers.get('content-type', ''):
                    try:
                        data = resp.json()
                        json_str = json.dumps(data, ensure_ascii=False)
                        if 'video' in json_str.lower() or 'mp4' in json_str.lower():
                            print(f"  *** 包含视频信息! ***")
                            # 提取视频URL
                            mp4s = re.findall(r'https?://[^\s"]+\.mp4[^\s"]*', json_str)
                            for m in mp4s[:3]:
                                print(f"    MP4: {m[:200]}")
                        print(f"  Response: {json_str[:500]}")
                    except:
                        print(f"  Response: {text[:300]}")
                else:
                    if 'video' in text.lower() or 'mp4' in text.lower():
                        print(f"  *** 包含视频引用! ***")
                    print(f"  Response: {text[:300]}")
            except Exception as e:
                print(f"  Error: {e}")


async def try_playwright_check():
    """检查是否有 playwright 可用"""
    print(f"\n{'='*60}")
    print("检查 Playwright/Selenium 可用性")

    try:
        import playwright
        print("✅ playwright 已安装")
    except ImportError:
        print("❌ playwright 未安装")

    try:
        from selenium import webdriver
        print("✅ selenium 已安装")
    except ImportError:
        print("❌ selenium 未安装")

    # 检查 chromium/chrome
    for browser in ['chromium', 'chromium-browser', 'google-chrome', 'chrome']:
        result = subprocess.run(['which', browser], capture_output=True, text=True)
        if result.returncode == 0:
            print(f"✅ {browser} found at: {result.stdout.strip()}")
        else:
            print(f"❌ {browser} not found")


async def main():
    # 1. yt-dlp 尝试
    print("=" * 60)
    print("Phase 1: yt-dlp 尝试")
    print("=" * 60)

    try_ytdlp(SHORT_URL, "原始短链")
    try_ytdlp(f"https://haohuo.jinritemai.com/views/product/item2?id={PRODUCT_ID}", "商品页面")
    try_ytdlp(f"https://haohuo.snssdk.com/views/product/item2?id={PRODUCT_ID}", "snssdk商品页")

    # 2. API 尝试
    print("\n" + "=" * 60)
    print("Phase 2: 商品页面深度分析")
    print("=" * 60)
    await try_douyin_product_api_v2(PRODUCT_ID)

    # 3. 反查视频
    print("\n" + "=" * 60)
    print("Phase 3: 反查商品关联视频")
    print("=" * 60)
    await try_douyin_search_product_video(PRODUCT_ID)

    # 4. 浏览器环境检查
    await try_playwright_check()

asyncio.run(main())
