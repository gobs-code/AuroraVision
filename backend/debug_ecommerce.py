"""
调试脚本：分析抖音商城商品页面HTML结构
在服务器上运行: python debug_ecommerce.py <url>
"""
import asyncio
import sys
import re
import json
import httpx
from urllib.parse import urlparse, parse_qs, unquote

UA_MOBILE = (
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
    "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"
)
UA_DESKTOP = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36"
)


async def debug_url(url: str):
    print("=" * 70)
    print(f"Input URL: {url}")
    print("=" * 70)

    # Step 1: 解析短链
    print("\n[Step 1] 解析短链...")
    resolved = url
    try:
        async with httpx.AsyncClient(
            timeout=15, follow_redirects=True,
            headers={"User-Agent": UA_MOBILE}
        ) as client:
            resp = await client.get(url)
            resolved = str(resp.url)
            print(f"  Resolved: {resolved}")
            print(f"  Status: {resp.status_code}")
    except Exception as e:
        print(f"  Error: {e}")

    # 解析URL参数
    parsed = urlparse(resolved)
    print(f"\n  Host: {parsed.hostname}")
    print(f"  Path: {parsed.path}")
    params = parse_qs(parsed.query)
    for k, v in sorted(params.items()):
        print(f"  Param: {k} = {v[0][:100] if v else ''}")

    # Step 2: 获取页面HTML
    for ua_name, ua in [("Mobile", UA_MOBILE), ("Desktop", UA_DESKTOP)]:
        print(f"\n[Step 2] 获取页面HTML ({ua_name})...")
        try:
            headers = {
                "User-Agent": ua,
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "zh-CN,zh;q=0.9",
                "Referer": "https://www.douyin.com/",
            }
            async with httpx.AsyncClient(
                timeout=20, follow_redirects=True, headers=headers
            ) as client:
                resp = await client.get(resolved)
                html = resp.text
                print(f"  Status: {resp.status_code}")
                print(f"  HTML length: {len(html)}")
                print(f"  Content-Type: {resp.headers.get('content-type', 'N/A')}")

                # 检查关键模式
                patterns_to_check = [
                    ("video_url/videoUrl", r'"video[_u]?[Uu]rl"'),
                    (".mp4", r'\.mp4'),
                    ("<video>", r'<video'),
                    ("playUrl/play_url", r'"play[_U]?[Uu]rl"'),
                    ("product_id", r'"product_?[iI]d"'),
                    ("goods_id", r'"goods_?[iI]d"'),
                    ("item_id", r'"item_?[iI]d"'),
                    ("window.__INIT", r'window\.__INIT'),
                    ("__NEXT_DATA__", r'__NEXT_DATA__'),
                    ("RENDER_DATA", r'RENDER_DATA'),
                    ("initialData", r'initialData'),
                    ("window.__data", r'window\.__data'),
                    ("JSON script", r'<script[^>]*type="application/json"'),
                    ("vod/douyinvod", r'(?:vod|douyinvod)'),
                    ("tos-cn/tosv", r'(?:tos-cn|tosv)'),
                    ("<img>标签数", r'<img[^>]+src'),
                    ("script标签数", r'<script'),
                ]
                print("\n  关键模式匹配:")
                for name, pat in patterns_to_check:
                    matches = re.findall(pat, html)
                    status = f"✅ {len(matches)}处" if matches else "❌"
                    print(f"    {name}: {status}")

                # 打印所有 <script> 标签的 type 属性
                scripts = re.findall(r'<script([^>]*)>', html)
                if scripts:
                    print(f"\n  Script标签属性:")
                    for i, s in enumerate(scripts[:20]):
                        print(f"    [{i}] <script{s}>")

                # 搜索所有可能的视频URL
                video_urls = re.findall(
                    r'(https?://[^"\'>\s]*(?:\.mp4|video|vod|play|stream|media)[^"\'>\s]*)',
                    html
                )
                if video_urls:
                    print(f"\n  找到的视频URL ({len(video_urls)}个):")
                    for i, vu in enumerate(set(video_urls)[:10]):
                        vu_clean = vu.replace("\\u002F", "/").replace("\\/", "/")
                        print(f"    [{i}] {vu_clean[:150]}")

                # 搜索所有JSON数据块
                json_blocks = re.findall(
                    r'<script[^>]*type="application/json"[^>]*>(.*?)</script>',
                    html, re.DOTALL
                )
                if json_blocks:
                    print(f"\n  JSON数据块 ({len(json_blocks)}个):")
                    for i, jb in enumerate(json_blocks[:5]):
                        print(f"    [{i}] length={len(jb)}, preview={jb[:200]}")

                # 搜索 window.xxx = {...} 数据
                window_data = re.findall(
                    r'window\.(\w+)\s*=\s*(\{.{20,}?\});?\s*(?:</script>|\n)',
                    html, re.DOTALL
                )
                if window_data:
                    print(f"\n  Window数据 ({len(window_data)}个):")
                    for name, data in window_data[:5]:
                        print(f"    window.{name} = (length={len(data)}) {data[:200]}")

                # 打印HTML片段 (前3000, 后2000)
                print(f"\n  --- HTML前3000字 ---")
                print(html[:3000])
                print(f"\n  --- HTML后2000字 ---")
                print(html[-2000:])

        except Exception as e:
            print(f"  Error: {e}")

    # Step 3: 尝试已知的抖音电商API
    print("\n[Step 3] 尝试抖音电商API...")

    # 从URL中提取各种可能的ID
    all_ids = {}
    for key in ['id', 'product_id', 'goods_id', 'item_id', 'promotion_id']:
        if key in params:
            all_ids[key] = params[key][0]
    # 从path中提取数字ID
    path_ids = re.findall(r'/(\d{10,})', resolved)
    if path_ids:
        all_ids['path_id'] = path_ids[0]

    print(f"  提取到的ID: {all_ids}")

    # 尝试多种API endpoint
    api_endpoints = []
    for id_name, id_val in all_ids.items():
        api_endpoints.extend([
            f"https://haohuo.jinritemai.com/views/product/item2?id={id_val}",
            f"https://haohuo.jinritemai.com/views/product/detail?id={id_val}",
            f"https://ec.snssdk.com/product/ajaxstaticitem?id={id_val}",
            f"https://haohuo.jinritemai.com/api/product/detail?id={id_val}",
        ])

    for api_url in api_endpoints:
        try:
            async with httpx.AsyncClient(
                timeout=10, follow_redirects=True,
                headers={
                    "User-Agent": UA_MOBILE,
                    "Referer": resolved,
                    "Accept": "application/json, text/plain, */*",
                }
            ) as client:
                resp = await client.get(api_url)
                print(f"\n  API: {api_url}")
                print(f"    Status: {resp.status_code}")
                print(f"    Content-Type: {resp.headers.get('content-type', 'N/A')}")
                body = resp.text[:2000]
                print(f"    Body: {body}")

                # 检查是否有视频URL
                if ".mp4" in body or "video" in body.lower():
                    print(f"    🎬 发现视频相关数据!")
        except Exception as e:
            print(f"\n  API: {api_url}")
            print(f"    Error: {e}")


if __name__ == "__main__":
    url = sys.argv[1] if len(sys.argv) > 1 else "https://v.douyin.com/ZJdNPkn-Rew"
    asyncio.run(debug_url(url))
