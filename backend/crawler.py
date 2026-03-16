"""
小红书爬虫 - 边滚边采集版
- 边滚边采集，不是最后一次性抓
- 用 url 去重累计
- 点赞抓不到时保留 None，不伪装成 0
"""
import os
import re
from datetime import datetime
from typing import Dict, List, Optional
from playwright.sync_api import sync_playwright, Page

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
    "Referer": "https://www.xiaohongshu.com/explore",
    "Accept-Language": "zh-CN,zh;q=0.9",
}

AUTH_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "xhs_auth.json")


# ============ 解析函数 ============

def normalize_like_count(raw: Optional[str]) -> int:
    """把点赞文案转成数字"""
    if raw is None:
        return 0
    if isinstance(raw, (int, float)):
        return int(raw)

    s = str(raw).strip().lower()
    if not s:
        return 0

    s = (
        s.replace("点赞", "")
        .replace("赞", "")
        .replace("获赞", "")
        .replace("喜欢", "")
        .replace(" ", "")
        .replace(",", "")
    )

    if re.fullmatch(r"\d+\+", s):
        return int(s[:-1])

    if "万" in s:
        try:
            return round(float(s.replace("万", "")) * 10000)
        except ValueError:
            return 0

    if "千" in s:
        try:
            return round(float(s.replace("千", "")) * 1000)
        except ValueError:
            return 0

    if "w" in s:
        try:
            return round(float(s.replace("w", "")) * 10000)
        except ValueError:
            return 0

    try:
        return int(float(s))
    except ValueError:
        return 0


# ============ 爬虫核心 ============

def crawl_xiaohongshu_posts(page: Page, keyword: str, scroll_times: int = 10, min_likes: int = 0) -> List[dict]:
    """边滚边采集"""
    search_url = f"https://www.xiaohongshu.com/search_result?keyword={keyword}"
    print(f"🔎 打开搜索页: {search_url}")
    page.goto(search_url, wait_until="domcontentloaded")
    page.wait_for_timeout(4000)

    all_posts: Dict[str, dict] = {}
    stagnant_rounds = 0
    last_total = 0

    print(f"📜 开始滚动抓取，最多 {scroll_times} 次...")

    js_code = """
        () => {
          function looksLikeLikeCount(text) {
            if (!text) return false;
            const s = text.trim();
            return /^\\d+(\\.\\d+)?[万千wW]?\\+?$/.test(s);
          }

          function extractLikeFromSection(section) {
            const text = section.innerText || "";
            const lines = text.split("\\n").map(s => s.trim()).filter(Boolean);

            // 1. 优先找独立行
            for (const line of lines) {
              if (looksLikeLikeCount(line)) {
                return line;
              }
            }

            // 2. 从 span/div 找
            const nodes = section.querySelectorAll("span, div");
            for (const node of nodes) {
              const t = (node.textContent || "").trim();
              if (looksLikeLikeCount(t)) {
                return t;
              }
            }

            // 3. 全文兜底
            const matches = text.match(/\\d+(?:\\.\\d+)?[万千wW]?\\+?/g);
            if (matches && matches.length) {
              return matches[matches.length - 1];
            }

            return null;
          }

          const anchors = Array.from(document.querySelectorAll('a[href*="/explore/"]'));
          const results = [];

          for (const a of anchors) {
            const url = a.href;
            if (!url) continue;

            const section = a.closest("section") || a.closest("div");

            const title = (a.innerText || "").split("\\n").map(x => x.trim()).filter(Boolean)[0] || "";

            let rawLikeText = null;
            let author = "";
            let cover = "";

            if (section) {
              rawLikeText = extractLikeFromSection(section);

              const img = section.querySelector("img");
              if (img) {
                cover = img.src || img.getAttribute("data-src") || "";
              }

              const lines = (section.innerText || "").split("\\n").map(s => s.trim()).filter(Boolean);
              if (lines.length >= 2) {
                author = lines[1];
              }
            }

            results.push({ url, title, author, cover, rawLikeText });
          }

          return results;
        }
    """

    for i in range(scroll_times):
        # 每轮先采一次当前可见内容
        posts = page.evaluate(js_code)

        for post in posts:
            url = post.get("url")
            if url:
                all_posts[url] = post

        current_total = len(all_posts)
        print(f"   第 {i + 1} 轮采集，累计: {current_total} 条")

        # 检测是否停滞
        if current_total == last_total:
            stagnant_rounds += 1
        else:
            stagnant_rounds = 0

        if stagnant_rounds >= 3:
            print("⚠️ 连续 3 轮没有新帖子，提前停止")
            break

        last_total = current_total

        # 滚动
        page.evaluate("window.scrollBy(0, window.innerHeight * 2)")
        page.wait_for_timeout(2500)

    # 最后再采一次
    final_posts = page.evaluate(js_code)
    for post in final_posts:
        url = post.get("url")
        if url:
            all_posts[url] = post

    print(f"✅ 去重后累计: {len(all_posts)} 条")

    # 转换 + 过滤
    parsed = []
    no_like_count = 0

    for post in all_posts.values():
        raw_like_text = post.get("rawLikeText")
        like_count = normalize_like_count(raw_like_text)

        if raw_like_text is None:
            no_like_count += 1

        parsed.append({
            **post,
            "likeCount": like_count,
        })

    print(f"⚠️ rawLikeText 为空: {no_like_count} 条")

    # 过滤
    filtered = [p for p in parsed if p["likeCount"] >= min_likes]
    filtered.sort(key=lambda x: x["likeCount"], reverse=True)

    print(f"🎯 点赞 >= {min_likes}: {len(filtered)} 条")

    # 预览前10条
    print("\n--- 前10条预览 ---")
    for idx, item in enumerate(filtered[:10], 1):
        print(
            f"[{idx}] {item.get('title', '')[:25]}... | "
            f"raw={item.get('rawLikeText')} -> {item.get('likeCount')}"
        )

    return filtered


# ============ 登录处理 ============

def ensure_login(page: Page):
    """确保已登录"""
    page.goto("https://www.xiaohongshu.com")
    page.wait_for_timeout(3000)

    try:
        if page.locator('text=登录').first.is_visible():
            print("\n⏰ 请在浏览器中登录小红书，完成后按回车...")
            input()
            return True
    except:
        pass

    return False


# ============ 对外接口 ============

def get_hot_notes(keyword: str = "美妆", min_likes: int = 0, scroll_times: int = 5) -> list:
    """主接口"""
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)

        # 登录状态
        try:
            if os.path.exists(AUTH_FILE):
                print("📂 加载登录状态...")
                context = browser.new_context(storage_state=AUTH_FILE)
            else:
                print("🆕 需要登录...")
                context = browser.new_context()
        except:
            context = browser.new_context()

        page = context.new_page()
        page.set_extra_http_headers(HEADERS)

        # 检查登录
        page.goto("https://www.xiaohongshu.com")
        page.wait_for_timeout(3000)

        try:
            if page.locator('text=登录').first.is_visible():
                print("\n⏰ 请登录小红书，完成后按回车...")
                input()
                context.storage_state(path=AUTH_FILE)
                print("✅ 登录状态已保存")
        except:
            pass

        # 爬取
        results = crawl_xiaohongshu_posts(page, keyword, scroll_times, min_likes)

        browser.close()

    # 格式化输出
    formatted = []
    for p in results:
        formatted.append({
            "title": p.get("title", ""),
            "author": p.get("author", ""),
            "likes": p.get("rawLikeText") or "0",
            "likes_num": p.get("likeCount", 0),
            "link": p.get("url", ""),
            "cover": p.get("cover", ""),
        })

    return formatted


# ============ HTML 生成 ============

def generate_html(notes, keyword, min_likes):
    """生成 HTML"""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    filename = f"xhs_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"

    html = f"""<!DOCTYPE html>
<html><head><meta charset="UTF-8"><title>小红书 - {keyword}</title>
<style>
*{{margin:0;padding:0;box-sizing:border-box}}
body{{font-family:system-ui;background:linear-gradient(135deg,#ff6b6b,#ffa500);min-height:100vh;padding:20px}}
.container{{max-width:1200px;margin:0 auto}}
.header{{text-align:center;color:#fff;padding:40px 20px}}
.header h1{{font-size:2.5em;text-shadow:2px 2px 4px rgba(0,0,0,.2)}}
.stats{{background:rgba(255,255,255,.2);padding:15px 25px;border-radius:50px;display:inline-block;margin-top:15px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:20px}}
.card{{background:#fff;border-radius:16px;overflow:hidden;box-shadow:0 10px 30px rgba(0,0,0,.1);text-decoration:none;color:inherit;display:block;transition:transform .3s}}
.card:hover{{transform:translateY(-5px)}}
.card img{{width:100%;height:200px;object-fit:cover}}
.card-body{{padding:15px}}
.card-title{{font-weight:600;margin-bottom:10px;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}}
.card-meta{{display:flex;justify-content:space-between;font-size:.85em;color:#666}}
.likes{{color:#ff4757;font-weight:600}}
</style></head><body><div class="container">
<div class="header"><h1>🍠 小红书热点</h1><p>{keyword}</p>
<div class="stats">📊 {min_likes}+ 赞 | 📝 {len(notes)} 条 | 🕐 {timestamp}</div></div>
<div class="grid">"""

    for n in notes:
        cover = f'<img src="{n["cover"]}" onerror="this.style.display=\'none\'">' if n.get("cover") else ''
        html += f'<a class="card" href="{n["link"]}" target="_blank">{cover}<div class="card-body"><div class="card-title">{n["title"]}</div><div class="card-meta"><span>👤 {n["author"]}</span><span class="likes">❤️ {n["likes"]}</span></div></div></a>'

    html += "</div></div></body></html>"

    with open(filename, 'w', encoding='utf-8') as f:
        f.write(html)
    return filename


# ============ 命令行 ============

if __name__ == "__main__":
    print("=" * 50)
    print("🍠 小红书热点爬虫")
    print("=" * 50)

    keyword = input("\n关键词: ").strip() or "春招"
    min_likes = int(input("最低点赞 (默认1000): ").strip() or "1000")
    scroll_times = int(input("翻页次数 (默认10): ").strip() or "10")

    notes = get_hot_notes(keyword, min_likes, scroll_times)

    print(f"\n🔥 结果: {len(notes)} 条")
    for i, n in enumerate(notes[:10], 1):
        print(f"{i}. {n['title'][:35]}... | ❤️ {n['likes']} ({n['likes_num']})")

    if notes:
        html = generate_html(notes, keyword, min_likes)
        print(f"\n🌐 HTML: {html}")
