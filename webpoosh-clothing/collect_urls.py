import sys
from urllib.parse import urljoin, urlparse
import requests
from bs4 import BeautifulSoup

sys.stdout.reconfigure(encoding="utf-8")

CATEGORY_URL = "https://www.webpoosh.com/category/%D8%B4%D9%84%D9%88%D8%A7%D8%B1-%D8%AC%DB%8C%D9%86?show=available"
OUTPUT_FILE = "product_urls.txt"
TARGET_COUNT = 130

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}


def is_valid_product_url(url: str) -> bool:
    parsed = urlparse(url)
    if parsed.netloc not in ("www.webpoosh.com", "webpoosh.com"):
        return False
    path = parsed.path.rstrip("/")
    # فقط صفحات محصول و رعایت قانون Disallow: /products/*/show در robots.txt
    if not path.startswith("/products/"):
        return False
    if path.endswith("/show"):
        return False
    return True


def main():
    resp = requests.get(CATEGORY_URL, headers=HEADERS, timeout=20)
    resp.raise_for_status()

    soup = BeautifulSoup(resp.text, "html.parser")
    seen = set()
    urls = []

    for a in soup.find_all("a", href=True):
        full_url = urljoin("https://www.webpoosh.com", a["href"].strip())
        # حذف query string و fragment برای جلوگیری از آدرس‌های تکراری
        parsed = urlparse(full_url)
        clean_url = f"{parsed.scheme}://{parsed.netloc}{parsed.path}".rstrip("/")

        if is_valid_product_url(clean_url) and clean_url not in seen:
            seen.add(clean_url)
            urls.append(clean_url)
            if len(urls) >= TARGET_COUNT:
                break

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        for u in urls:
            f.write(u + "\n")

    print(f"تعداد آدرس‌های یکتای ذخیره‌شده در {OUTPUT_FILE}: {len(urls)}")
    print("۵ آدرس اول:")
    for u in urls[:5]:
        print("  -", u)
    print("۵ آدرس آخر:")
    for u in urls[-5:]:
        print("  -", u)


if __name__ == "__main__":
    main()
