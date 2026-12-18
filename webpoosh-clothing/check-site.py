import sys
import requests
from bs4 import BeautifulSoup

# تنظیم خروجی ترمینال روی UTF-8 برای نمایش صحیح فارسی در ویندوز
sys.stdout.reconfigure(encoding="utf-8")

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}


def fetch_url(url: str):
    try:
        resp = requests.get(url, headers=HEADERS, timeout=20)
        return resp
    except Exception as e:
        print(f"خطا در دریافت {url}: {e}")
        return None


def main():
    print("=" * 60)
    print("1) بررسی robots.txt")
    print("=" * 60)
    robots_url = "https://www.webpoosh.com/robots.txt"
    resp = fetch_url(robots_url)
    if resp is not None:
        print(f"Status Code: {resp.status_code}")
        print(resp.text)

    print("=" * 60)
    print("2) بررسی sitemap.xml پیش‌فرض")
    print("=" * 60)
    sitemap_url = "https://www.webpoosh.com/sitemap.xml"
    resp_sm = fetch_url(sitemap_url)
    if resp_sm is not None:
        print(f"Status Code: {resp_sm.status_code}")
        print(f"Content-Type: {resp_sm.headers.get('Content-Type')}")
        print("بخشی از محتوا (۵۰۰ کاراکتر اول):")
        print(resp_sm.text[:500])

    print("=" * 60)
    print("3) بررسی صفحه دسته‌بندی شلوار جین (بدون Query String)")
    print("=" * 60)
    cat_url = "https://www.webpoosh.com/category/%D8%B4%D9%84%D9%88%D8%A7%D8%B1-%D8%AC%DB%8C%D9%86"
    resp_cat = fetch_url(cat_url)
    if resp_cat is not None:
        print(f"Status Code: {resp_cat.status_code}")
        print(f"Final URL: {resp_cat.url}")
        soup = BeautifulSoup(resp_cat.text, "html.parser")
        title = soup.title.string.strip() if soup.title and soup.title.string else "ندارد"
        print(f"Page Title: {title}")

        # پیدا کردن لینک‌های احتمالی محصولات
        all_links = [a.get("href", "") for a in soup.find_all("a", href=True)]
        product_like = [
            link for link in all_links
            if "/product/" in link or "/p/" in link or "/products/" in link
        ]
        unique_product_links = list(dict.fromkeys(product_like))
        print(f"تعداد کل تگ‌های <a>: {len(all_links)}")
        print(f"تعداد لینک‌های یکتای شبیه محصول: {len(unique_product_links)}")
        if unique_product_links:
            print("نمونه ۵ لینک محصول اول:")
            for link in unique_product_links[:5]:
                print("  -", link)


if __name__ == "__main__":
    main()