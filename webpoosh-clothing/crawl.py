import asyncio
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

from crawlee import ConcurrencySettings
from crawlee.crawlers import BeautifulSoupCrawler, BeautifulSoupCrawlingContext
from crawlee.http_clients import HttpxHttpClient

sys.stdout.reconfigure(encoding="utf-8")

# ==================================================
# تنظیمات قابل تغییر کراولر (مطابق خواسته تمرین)
# ==================================================
MAX_PRODUCTS = 130  # با تغییر این عدد می‌توانید تعداد محصولات را کم یا زیاد کنید
URLS_FILE = Path("product_urls.txt")
DOCUMENTS_DIR = Path("documents")
FAILED_FILE = Path("failed_urls.txt")
SKIPPED_FILE = Path("skipped_urls.txt")


def clean_text(text: str) -> str:
    if not text:
        return ""
    return re.sub(r"\s+", " ", text).strip()


def extract_product_id(url: str, soup) -> str:
    desc_links = soup.select_one(".product_detail_description_links")
    if desc_links:
        m = re.search(r"کد\s*محصول\s*[:：]?\s*([0-9۰-۹]+)", desc_links.get_text(" ", strip=True))
        if m:
            return m.group(1)
    path = urlparse(url).path.rstrip("/")
    m2 = re.search(r"(\d+)$", path)
    if m2:
        return m2.group(1)
    return str(abs(hash(url)) % 10**8)


def parse_json_ld(soup) -> dict:
    for sc in soup.find_all("script", type="application/ld+json"):
        raw = (sc.string or sc.get_text() or "").strip()
        if not raw:
            continue
        try:
            data = json.loads(raw)
            if isinstance(data, dict) and data.get("@type") == "Product":
                return data
            if isinstance(data, list):
                for item in data:
                    if isinstance(item, dict) and item.get("@type") == "Product":
                        return item
        except Exception:
            continue
    return {}


async def main() -> None:
    DOCUMENTS_DIR.mkdir(parents=True, exist_ok=True)

    if not URLS_FILE.exists():
        print(f"فایل {URLS_FILE} پیدا نشد!")
        return

    all_urls = [
        line.strip()
        for line in URLS_FILE.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    target_urls = all_urls[:MAX_PRODUCTS]
    print(f"شروع کراول برای {len(target_urls)} آدرس (MAX_PRODUCTS={MAX_PRODUCTS})...")

    saved_ids = set()
    saved_count = 0

    crawler = BeautifulSoupCrawler(
        http_client=HttpxHttpClient(),
        respect_robots_txt_file=True,
        max_requests_per_crawl=len(target_urls),
        concurrency_settings=ConcurrencySettings(
            min_concurrency=1,
            desired_concurrency=2,
            max_concurrency=2,
            max_tasks_per_minute=20,
        ),
    )

    @crawler.router.default_handler
    async def request_handler(context: BeautifulSoupCrawlingContext) -> None:
        nonlocal saved_count
        url = context.request.url
        soup = context.soup

        ld = parse_json_ld(soup)

        # ۱. عنوان محصول
        h1 = soup.select_one("h1.product__details-title") or soup.find("h1")
        title = clean_text(h1.get_text(" ", strip=True)) if h1 else clean_text(ld.get("name", ""))
        if not title:
            with SKIPPED_FILE.open("a", encoding="utf-8") as sf:
                sf.write(f"{url} | بدون عنوان\n")
            context.log.warning(f"رد شد (بدون عنوان): {url}")
            return

        # ۲. شناسه محصول
        product_id = extract_product_id(url, soup)
        if product_id in saved_ids:
            context.log.info(f"تکراری رد شد: {product_id}")
            return

        # ۳. دسته‌بندی از Breadcrumb
        bc_items = [
            clean_text(a.get_text(" ", strip=True))
            for a in soup.select(".breadcrumb li, .breadcrumb a")
            if clean_text(a.get_text(" ", strip=True))
        ]
        unique_bc = list(dict.fromkeys(bc_items))
        category = " > ".join(unique_bc) if unique_bc else "شلوار جین مردانه"

        # ۴. قیمت و وضعیت موجودی
        offers = ld.get("offers", {}) if isinstance(ld.get("offers"), dict) else {}
        price_el = soup.select_one(".money.new-price")
        if price_el:
            price = clean_text(price_el.get_text(" ", strip=True))
        elif offers.get("price"):
            price = clean_text(f"{offers.get('price')} {offers.get('priceCurrency', 'تومان')}")
        else:
            price = "نامشخص"

        avail_raw = str(offers.get("availability", ""))
        availability = "موجود" if "InStock" in avail_raw else "ناموجود"

        # ۵. امتیاز کاربران
        agg = ld.get("aggregateRating", {}) if isinstance(ld.get("aggregateRating"), dict) else {}
        rating_val = clean_text(str(agg.get("ratingValue", "")))
        rating_cnt = clean_text(str(agg.get("ratingCount", "")))
        rating = f"{rating_val} از 5 ({rating_cnt} رای)" if rating_val else "ثبت نشده"

        # ۶. رنگ و سایزها
        color_el = soup.select_one(".product-color-variations")
        color_text = ""
        if color_el:
            m_col = re.search(r"رنگ انتخابی شما\s*[:：]?\s*([^\d\n]+)", color_el.get_text(" ", strip=True))
            if m_col:
                color_text = clean_text(m_col.group(1))

        sizes = [
            clean_text(el.get_text(" ", strip=True))
            for el in soup.select(".product-size-swatches .product-size")
            if clean_text(el.get_text(" ", strip=True))
        ]
        sizes_text = "، ".join(dict.fromkeys(sizes)) if sizes else "نامشخص"

        # ۷. توضیحات محصول
        description = clean_text(ld.get("description", ""))
        meta_desc = soup.find("meta", attrs={"name": "description"})
        if not description and meta_desc and meta_desc.get("content"):
            description = clean_text(meta_desc["content"])

        # ۸. مشخصات فنی و نکات نگهداری
        specs_parts = []
        if color_text:
            specs_parts.append(f"رنگ: {color_text}")
        if sizes_text != "نامشخص":
            specs_parts.append(f"سایزها: {sizes_text}")

        for tbl in soup.find_all("table"):
            for tr in tbl.find_all("tr"):
                cells = [clean_text(c.get_text(" ", strip=True)) for c in tr.find_all(["th", "td"])]
                cells = [c for c in cells if c]
                if cells:
                    specs_parts.append(" - ".join(cells))

        for tab in soup.select(".tab-pane, .product-description, .product-specifications"):
            txt = clean_text(tab.get_text(" ", strip=True))
            if txt and len(txt) > 15 and txt not in specs_parts:
                specs_parts.append(txt)

        specifications = "\n".join(dict.fromkeys(specs_parts)) if specs_parts else "ثبت نشده"

        # ۹. نظرات کاربران
        reviews_list = [
            clean_text(el.get_text(" ", strip=True))
            for el in soup.select(".review__description, .comment-text, .user-review")
            if clean_text(el.get_text(" ", strip=True))
        ]
        reviews = "\n".join(dict.fromkeys(reviews_list)) if reviews_list else "نظری ثبت نشده است."

        content = (
            f"Product ID: {product_id}\n"
            f"Title: {title}\n"
            f"Category: {category}\n"
            f"Price: {price}\n"
            f"Availability: {availability}\n"
            f"Rating: {rating}\n"
            f"URL: {url}\n\n"
            f"Description:\n{description}\n\n"
            f"Specifications:\n{specifications}\n\n"
            f"Reviews:\n{reviews}\n"
        )

        out_path = DOCUMENTS_DIR / f"product_{product_id}.txt"
        out_path.write_text(content, encoding="utf-8")
        saved_ids.add(product_id)
        saved_count += 1
        context.log.info(f"[{saved_count}/{len(target_urls)}] ذخیره شد: {out_path.name} -> {title}")

    @crawler.failed_request_handler
    async def failed_handler(context: BeautifulSoupCrawlingContext, error: Exception) -> None:
        with FAILED_FILE.open("a", encoding="utf-8") as ff:
            ff.write(f"{context.request.url} | {error}\n")
        context.log.error(f"خطا در دریافت {context.request.url}: {error}")

    await crawler.run(target_urls)
    print(f"\nپایان کراول! تعداد فایل‌های ذخیره‌شده: {saved_count}")


if __name__ == "__main__":
    asyncio.run(main())
