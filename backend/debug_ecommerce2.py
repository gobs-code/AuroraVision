"""
调试脚本2：专门测试抖音电商API接口
在服务器上运行: python debug_ecommerce2.py
"""
import asyncio
import re
import json
import httpx
from urllib.parse import urlparse, parse_qs, unquote, quote

PRODUCT_ID = "3798839689427943470"

UA_MOBILE = (
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
    "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"
)
UA_DESKTOP = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36"
)
UA_DOUYIN_APP = (
    "com.ss.android.ugc.aweme/290100 (Linux; U; Android 14; zh_CN; Pixel 8; "
    "Build/UQ1A.240205.002; Cronet/TTNetVersion:72bfc9e8 2024-02-01 QuicVersion:)"
)


async def main():
    pid = PRODUCT_ID
    print(f"商品ID: {pid}")
    print("=" * 70)

    # ─── 1. haohuo.snssdk.com 系列 API ───
    snssdk_apis = [
        f"https://haohuo.snssdk.com/product/ajaxstaticitem?id={pid}&b_type_new=0",
        f"https://haohuo.snssdk.com/product/ajaxstaticitem?product_id={pid}",
        f"https://haohuo.snssdk.com/product/detail?id={pid}",
        f"https://haohuo.snssdk.com/product/detail?product_id={pid}",
        f"https://haohuo.snssdk.com/api/product/detail?id={pid}",
        f"https://haohuo.snssdk.com/api/product/detail?product_id={pid}",
        f"https://haohuo.snssdk.com/ecommerce/trade/detail/api/get_product_detail?product_id={pid}",
    ]

    # ─── 2. jinritemai API 系列 ───
    jinritemai_apis = [
        f"https://haohuo.jinritemai.com/ecommerce/trade/detail/api/get_product_detail?product_id={pid}",
        f"https://haohuo.jinritemai.com/ecommerce/trade/detail/api/product/detail?product_id={pid}",
        f"https://haohuo.jinritemai.com/product/detail?id={pid}",
        f"https://haohuo.jinritemai.com/ecommerce/trade/product/detail?id={pid}",
    ]

    # ─── 3. 抖音电商开放API ───
    douyin_ecom_apis = [
        f"https://ec.snssdk.com/product/detail?id={pid}",
        f"https://aweme.snssdk.com/aweme/v1/commerce/product/detail/?product_id={pid}",
    ]

    # ─── 4. 抖音主站API (通过 kol_id 找视频) ───
    # 从URL参数中提取 kol_id = 99514375927
    kol_id = "99514375927"
    douyin_video_apis = [
        f"https://www.iesdouyin.com/web/api/v2/aweme/post/?sec_uid=&count=20&max_cursor=0",
        f"https://www.douyin.com/aweme/v1/web/aweme/detail/?aweme_id={pid}",
    ]

    all_groups = [
        ("haohuo.snssdk.com APIs", snssdk_apis),
        ("jinritemai.com APIs", jinritemai_apis),
        ("抖音电商 APIs", douyin_ecom_apis),
        ("抖音主站 APIs", douyin_video_apis),
    ]

    for ua_name, ua in [("Mobile UA", UA_MOBILE), ("Douyin App UA", UA_DOUYIN_APP), ("Desktop UA", UA_DESKTOP)]:
        print(f"\n{'='*70}")
        print(f"  使用 {ua_name}")
        print(f"{'='*70}")

        for group_name, apis in all_groups:
            print(f"\n--- {group_name} ---")
            for api_url in apis:
                try:
                    headers = {
                        "User-Agent": ua,
                        "Accept": "application/json, text/plain, */*",
                        "Accept-Language": "zh-CN,zh;q=0.9",
                        "Referer": "https://haohuo.jinritemai.com/",
                    }
                    async with httpx.AsyncClient(
                        timeout=10, follow_redirects=True, headers=headers
                    ) as client:
                        resp = await client.get(api_url)
                        ct = resp.headers.get('content-type', '')
                        body = resp.text[:500]

                        # 判断是否是JSON
                        is_json = 'json' in ct or body.strip().startswith('{') or body.strip().startswith('[')
                        is_html = 'html' in ct or body.strip().startswith('<!') or body.strip().startswith('<html')

                        status_icon = "✅" if resp.status_code == 200 and is_json else "❌"
                        print(f"  {status_icon} {api_url}")
                        print(f"     Status={resp.status_code} CT={ct[:40]} {'JSON' if is_json else 'HTML' if is_html else 'Other'}")

                        if is_json and resp.status_code == 200:
                            # 解析JSON看有没有视频
                            try:
                                data = resp.json()
                                print(f"     Keys: {list(data.keys())[:10]}")
                                # 递归搜索 video 相关字段
                                found = search_video_fields(data)
                                if found:
                                    print(f"     🎬 视频字段: {found[:3]}")
                                else:
                                    print(f"     ℹ️ 未发现视频字段")
                                print(f"     Data preview: {json.dumps(data, ensure_ascii=False)[:300]}")
                            except:
                                print(f"     Body: {body}")
                        elif not is_html:
                            print(f"     Body: {body[:200]}")

                except Exception as e:
                    print(f"  ❌ {api_url}")
                    print(f"     Error: {e}")

    # ─── 5. 尝试从 goods_detail 参数提取信息 ───
    print(f"\n{'='*70}")
    print("  解析 goods_detail URL参数")
    print(f"{'='*70}")
    goods_detail_encoded = "%7B%22title%22%3A%22C2%E9%A1%BA%E4%B8%B0%E4%BA%AC%E4%B8%9C%E4%BA%91%E5%8D%97%E8%84%86%E7%94%9C%E8%93%9D%E8%8E%9315-24mm%2B100g%2A2%E7%9B%92%E5%87%80%E9%87%8D200g%E8%B5%B7%E5%86%85%E9%99%84%E6%9E%9C%E5%BE%84%E5%8D%A1%22%2C%22sales%22%3A930%2C%22img%22%3A%7B%22uri%22%3A%22ecom-shop-material%2Fjpeg_m_14e65024adc3830e2c1a23ee2634e951_sx_312754_www600-600%22%2C%22url_list%22%3A%5B%22https%3A%2F%2Fp3-item.ecombdimg.com%2Fimg%2Fecom-shop-material%2Fjpeg_m_14e65024adc3830e2c1a23ee2634e951_sx_312754_www600-600~tplv-5mmsx3fupr-image.png%22%2C%22https%3A%2F%2Fp26-item.ecombdimg.com%2Fimg%2Fecom-shop-material%2Fjpeg_m_14e65024adc3830e2c1a23ee2634e951_sx_312754_www600-600~tplv-5mmsx3fupr-image.png%22%5D%2C%22width%22%3A100%2C%22height%22%3A100%7D%2C%22min_price%22%3A7190%2C%22max_price%22%3A14990%7D"
    try:
        goods_json = unquote(goods_detail_encoded)
        goods_data = json.loads(goods_json)
        print(f"  商品标题: {goods_data.get('title')}")
        print(f"  销量: {goods_data.get('sales')}")
        print(f"  价格: ¥{goods_data.get('min_price', 0)/100:.2f} - ¥{goods_data.get('max_price', 0)/100:.2f}")
        img = goods_data.get('img', {})
        print(f"  图片URI: {img.get('uri')}")
        for i, u in enumerate(img.get('url_list', [])):
            print(f"  图片URL[{i}]: {u}")
    except Exception as e:
        print(f"  Error: {e}")


def search_video_fields(data, path="", depth=0):
    """递归搜索JSON中的视频相关字段"""
    if depth > 5:
        return []
    found = []
    if isinstance(data, dict):
        for k, v in data.items():
            k_lower = k.lower()
            if any(kw in k_lower for kw in ["video", "mp4", "play", "vod", "stream"]):
                found.append(f"{path}.{k}={str(v)[:100]}")
            if isinstance(v, (dict, list)):
                found.extend(search_video_fields(v, f"{path}.{k}", depth + 1))
    elif isinstance(data, list):
        for i, item in enumerate(data[:5]):
            if isinstance(item, (dict, list)):
                found.extend(search_video_fields(item, f"{path}[{i}]", depth + 1))
    return found


if __name__ == "__main__":
    asyncio.run(main())
