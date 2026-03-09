#!/usr/bin/env python3
"""
调试脚本：探索抖音商城商品页面的视频提取方法。
在服务器Docker容器内运行。
"""
import asyncio
import httpx
import json
import re
from urllib.parse import urlparse, parse_qs, unquote

# 测试链接 - 需要先解析短链
TEST_SHORT_URL = "https://v.douyin.com/ZJdNPkn-Rew/"

UA_MOBILE = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"
UA_DESKTOP = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
UA_ANDROID = "Mozilla/5.0 (Linux; Android 14; Pixel 8 Pro) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36"
UA_DOUYIN = "com.ss.android.ugc.aweme/290100 (Linux; U; Android 14; zh_CN; Pixel 8; Build/UQ1A.231205.015; Cronet/TTNetVersion:b3370a6d 2024-01-09 QuicVersion:47946d2a 2023-07-10)"


async def resolve_short_url(url: str) -> str:
    """解析短链获取最终URL"""
    for ua in [UA_MOBILE, UA_DESKTOP, UA_DOUYIN]:
        try:
            async with httpx.AsyncClient(timeout=15, follow_redirects=True) as client:
                resp = await client.get(url, headers={"User-Agent": ua})
                final = str(resp.url)
                print(f"[UA: {ua[:30]}...] -> {final[:200]}")
                return final
        except Exception as e:
            print(f"[UA: {ua[:30]}...] Failed: {e}")
    return url


def extract_product_id(url: str) -> str:
    """从URL中提取product_id"""
    parsed = urlparse(url)
    params = parse_qs(parsed.query)

    # 直接参数
    for key in ['id', 'product_id', 'goods_id', 'item_id']:
        if key in params:
            return params[key][0]

    # URL路径
    m = re.search(r'/product/(\d+)', url)
    if m:
        return m.group(1)

    # detail_schema
    if 'detail_schema' in params:
        schema = unquote(unquote(params['detail_schema'][0]))
        m = re.search(r'product_id[=%]3D(\d+)', schema)
        if m:
            return m.group(1)

    return None


def extract_goods_detail(url: str) -> dict:
    """完整解析 goods_detail 参数"""
    parsed = urlparse(url)
    params = parse_qs(parsed.query)
    if 'goods_detail' in params:
        try:
            gd_raw = params['goods_detail'][0]
            gd_json = unquote(gd_raw)
            gd = json.loads(gd_json)
            return gd
        except:
            pass
    return {}


async def try_product_apis(product_id: str, resolved_url: str):
    """尝试各种API获取商品视频"""

    apis = [
        # 抖音电商商品详情 API
        {
            "name": "haohuo.snssdk.com/product/detail",
            "url": f"https://haohuo.snssdk.com/product/detail?id={product_id}",
            "headers": {"User-Agent": UA_DOUYIN}
        },
        {
            "name": "haohuo.snssdk.com/product/ajaxStapowerful",
            "url": f"https://haohuo.snssdk.com/product/ajaxStapowerful?id={product_id}",
            "headers": {"User-Agent": UA_DOUYIN}
        },
        # ec.snssdk.com 系列
        {
            "name": "ec.snssdk.com/product/lubanajaxstapowerful",
            "url": f"https://ec.snssdk.com/product/lubanajaxstapower?id={product_id}",
            "headers": {"User-Agent": UA_DOUYIN}
        },
        {
            "name": "ec.snssdk.com/product/fxgajax/detail",
            "url": f"https://ec.snssdk.com/product/fxgajax/detail?id={product_id}",
            "headers": {"User-Agent": UA_DOUYIN}
        },
        # 抖店/精选联盟 API
        {
            "name": "buyin.jinritemai.com/api/goodsDetail",
            "url": f"https://buyin.jinritemai.com/api/goodsDetail/getGoodsDetail?product_id={product_id}",
            "headers": {"User-Agent": UA_DESKTOP, "Referer": "https://buyin.jinritemai.com/"}
        },
        # haohuo.jinritemai.com 自身API
        {
            "name": "haohuo.jinritemai.com/api/product/detail",
            "url": f"https://haohuo.jinritemai.com/api/product/detail?id={product_id}",
            "headers": {"User-Agent": UA_MOBILE}
        },
        {
            "name": "haohuo.jinritemai.com/views/product/detail",
            "url": f"https://haohuo.jinritemai.com/views/product/detail?id={product_id}",
            "headers": {"User-Agent": UA_MOBILE}
        },
        # 尝试直接访问商品页（带不同参数）
        {
            "name": "haohuo item2 page (Mobile)",
            "url": f"https://haohuo.jinritemai.com/views/product/item2?id={product_id}",
            "headers": {"User-Agent": UA_MOBILE}
        },
        {
            "name": "haohuo item2 page (Desktop)",
            "url": f"https://haohuo.jinritemai.com/views/product/item2?id={product_id}",
            "headers": {"User-Agent": UA_DESKTOP}
        },
        # 直接用Douyin API
        {
            "name": "Douyin SSR page (resolved URL)",
            "url": resolved_url,
            "headers": {"User-Agent": UA_DESKTOP, "Referer": "https://www.douyin.com/"}
        },
    ]

    async with httpx.AsyncClient(timeout=20, follow_redirects=True) as client:
        for api in apis:
            print(f"\n{'='*60}")
            print(f"API: {api['name']}")
            print(f"URL: {api['url'][:150]}")
            try:
                resp = await client.get(api["url"], headers=api["headers"])
                print(f"Status: {resp.status_code}")
                print(f"Content-Type: {resp.headers.get('content-type', 'N/A')}")
                print(f"Length: {len(resp.text)}")

                text = resp.text

                # 检查是否为JSON
                if 'json' in resp.headers.get('content-type', ''):
                    try:
                        data = resp.json()
                        print(f"JSON keys: {list(data.keys()) if isinstance(data, dict) else type(data)}")
                        # 递归搜索 video 关键词
                        json_str = json.dumps(data, ensure_ascii=False)
                        if 'video' in json_str.lower():
                            print("*** FOUND 'video' in JSON response! ***")
                            # 提取video相关字段
                            video_matches = re.findall(r'"[^"]*video[^"]*"\s*:\s*(?:"[^"]*"|{[^}]*}|\[[^\]]*\])', json_str, re.I)
                            for vm in video_matches[:10]:
                                print(f"  VIDEO FIELD: {vm[:200]}")
                        if 'mp4' in json_str.lower():
                            print("*** FOUND 'mp4' in JSON response! ***")
                            mp4_matches = re.findall(r'https?://[^\s"<>]+\.mp4[^\s"<>]*', json_str)
                            for m in mp4_matches[:5]:
                                print(f"  MP4 URL: {m[:200]}")
                        print(f"Full JSON (first 1000): {json_str[:1000]}")
                    except:
                        pass

                # 在HTML中搜索视频相关内容
                video_patterns = [
                    r'https?://[^\s"\'<>]+\.mp4[^\s"\'<>]*',
                    r'"video_url"\s*:\s*"([^"]+)"',
                    r'"playUrl"\s*:\s*"([^"]+)"',
                    r'"play_url"\s*:\s*"([^"]+)"',
                    r'"src"\s*:\s*"(https?://[^"]+(?:video|mp4|m3u8)[^"]*)"',
                    r'video\.src\s*=\s*["\']([^"\']+)["\']',
                    r'<video[^>]+src=["\']([^"\']+)["\']',
                    r'"url"\s*:\s*"(https?://[^"]+(?:\.mp4|video|vod|play)[^"]*)"',
                ]

                found_any = False
                for pat in video_patterns:
                    matches = re.findall(pat, text)
                    if matches:
                        found_any = True
                        print(f"  Pattern [{pat[:40]}...]: {len(matches)} matches")
                        for m in matches[:3]:
                            print(f"    -> {m[:200]}")

                if not found_any and len(text) < 500:
                    print(f"Full response: {text[:500]}")

                # 搜索 window.__INITIAL_STATE__ 或其他SSR数据
                ssr_patterns = [
                    r'window\.__INITIAL_STATE__\s*=\s*({.*?});?\s*</script>',
                    r'window\.__INITIAL_PROPS__\s*=\s*({.*?});?\s*</script>',
                    r'window\.__DATA__\s*=\s*({.*?});?\s*</script>',
                    r'window\.data\s*=\s*({.*?});?\s*</script>',
                ]
                for pat in ssr_patterns:
                    m = re.search(pat, text, re.DOTALL)
                    if m:
                        ssr_text = m.group(1)[:2000]
                        print(f"  SSR DATA found ({pat[:30]}...): {ssr_text[:500]}")
                        if 'video' in ssr_text.lower():
                            print("  *** SSR data contains 'video'! ***")

            except Exception as e:
                print(f"Error: {e}")


async def main():
    print("=" * 60)
    print("Step 1: 解析短链")
    print("=" * 60)
    resolved = await resolve_short_url(TEST_SHORT_URL)

    print(f"\n解析后URL: {resolved}")

    print("\n" + "=" * 60)
    print("Step 2: 解析 goods_detail")
    print("=" * 60)
    gd = extract_goods_detail(resolved)
    if gd:
        print(f"goods_detail 完整内容:")
        print(json.dumps(gd, ensure_ascii=False, indent=2)[:3000])
        # 特别检查视频相关字段
        gd_str = json.dumps(gd, ensure_ascii=False)
        if 'video' in gd_str.lower():
            print("\n*** goods_detail 包含 video 字段! ***")
        if 'mp4' in gd_str.lower():
            print("\n*** goods_detail 包含 mp4! ***")
    else:
        print("未找到 goods_detail 参数")

    print("\n" + "=" * 60)
    print("Step 3: 提取 product_id")
    print("=" * 60)
    pid = extract_product_id(resolved)
    print(f"Product ID: {pid}")

    if pid:
        print("\n" + "=" * 60)
        print("Step 4: 尝试各种 API")
        print("=" * 60)
        await try_product_apis(pid, resolved)

    # 额外：尝试用抖音视频页面格式访问
    if pid:
        print("\n" + "=" * 60)
        print("Step 5: 尝试构造抖音视频页面URL")
        print("=" * 60)
        video_urls = [
            f"https://www.douyin.com/video/{pid}",
            f"https://www.iesdouyin.com/share/video/{pid}/",
            f"https://www.iesdouyin.com/web/api/v2/aweme/iteminfo/?item_ids={pid}",
        ]
        async with httpx.AsyncClient(timeout=20, follow_redirects=True) as client:
            for vurl in video_urls:
                print(f"\nTrying: {vurl}")
                try:
                    resp = await client.get(vurl, headers={"User-Agent": UA_DESKTOP})
                    print(f"Status: {resp.status_code}, Length: {len(resp.text)}")
                    text = resp.text[:2000]
                    if 'video' in text.lower() or 'mp4' in text.lower():
                        print(f"Contains video reference!")
                        mp4s = re.findall(r'https?://[^\s"\'<>]+\.mp4[^\s"\'<>]*', text)
                        for m in mp4s[:3]:
                            print(f"  MP4: {m[:200]}")
                    else:
                        print(f"Response: {text[:300]}")
                except Exception as e:
                    print(f"Error: {e}")

asyncio.run(main())
