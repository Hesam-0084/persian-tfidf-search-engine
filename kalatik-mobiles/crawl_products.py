import asyncio
import json
import re
from pathlib import Path

from crawlee import ConcurrencySettings
from crawlee.configuration import Configuration
from crawlee.crawlers import (
    BeautifulSoupCrawler,
    BeautifulSoupCrawlingContext,
    BasicCrawlingContext,
)
from crawlee.request_loaders import ThrottlingRequestManager
from crawlee.storages import RequestQueue


# ==========================================
# تنظیمات پروژه
# ==========================================

BASE_DIR = Path(__file__).parent

URLS_FILE = BASE_DIR / "mobile_urls.txt"
DOCUMENTS_DIR = BASE_DIR / "documents"

# تعداد محصولات برای اجرای اصلی کراولر
TEST_LIMIT = 130

# مسیر ذخیره اطلاعات داخلی Crawlee برای اجرای نهایی
STORAGE_DIR = BASE_DIR / "crawlee_storage_products_final"


# ==========================================
# توابع استخراج اطلاعات
# ==========================================

def clean_text(element):
    if not element:
        return None

    return element.get_text(" ", strip=True)


def find_product(data):
    if isinstance(data, list):
        for item in data:
            result = find_product(item)

            if result:
                return result

    elif isinstance(data, dict):
        product_type = data.get("@type", [])

        if isinstance(product_type, str):
            product_type = [product_type]

        if "Product" in product_type:
            return data

        for value in data.values():
            result = find_product(value)

            if result:
                return result

    return None


def extract_specifications(soup):
    specifications = {}

    feature_groups = soup.select(
        "#product-features .group-features"
    )

    for group in feature_groups:
        group_name = clean_text(
            group.select_one(".group-title")
        )

        items = []

        for row in group.select(".item-row"):
            name = clean_text(
                row.select_one(".item-name")
            )

            value = clean_text(
                row.select_one(".item-value")
            )

            if name and value:
                items.append({
                    "name": name,
                    "value": value
                })

        if items:
            specifications[group_name or "سایر مشخصات"] = items

    return specifications


def extract_reviews(soup):
    reviews = []

    comments = soup.select(
        ".product-comments-cont .comment-cont"
    )

    for comment in comments:
        name = clean_text(
            comment.select_one(".comment-name")
        )

        badge = clean_text(
            comment.select_one(".comment-badge")
        )

        date = clean_text(
            comment.select_one(".comment-date")
        )

        content = clean_text(
            comment.select_one(".comment-desc")
        )

        vote_up = clean_text(
            comment.select_one(".btn-vote-up .vote-count")
        )

        vote_down = clean_text(
            comment.select_one(".btn-vote-down .vote-count")
        )

        if not any([name, date, content]):
            continue

        reviews.append({
            "user_name": name,
            "user_badge": badge,
            "date": date,
            "text": content,
            "votes": {
                "positive": vote_up,
                "negative": vote_down
            }
        })

    return reviews


def extract_product(soup, url):
    product_id_match = re.search(
        r"/product/(\d+)",
        url
    )

    product_id = product_id_match.group(1) if product_id_match else "unknown"

    product = None

    for script in soup.find_all(
        "script",
        type="application/ld+json"
    ):
        try:
            json_data = json.loads(
                script.string or script.get_text()
            )

            product = find_product(json_data)

            if product:
                break

        except (json.JSONDecodeError, TypeError):
            continue

    if not product:
        product = {}

    brand_data = product.get("brand", {})

    brand = (
        brand_data.get("name")
        if isinstance(brand_data, dict)
        else brand_data
    )

    rating = product.get("aggregateRating", {}) or {}

    if not isinstance(rating, dict):
        rating = {}

    offers = product.get("offers", {}) or {}

    if isinstance(offers, list):
        offers = offers[0] if offers else {}

    if not isinstance(offers, dict):
        offers = {}

    nested_offer = offers.get("offers", {})

    if isinstance(nested_offer, list):
        nested_offer = nested_offer[0] if nested_offer else {}

    if not isinstance(nested_offer, dict):
        nested_offer = {}

    price = nested_offer.get(
        "price",
        offers.get("lowPrice")
    )

    currency = nested_offer.get(
        "priceCurrency",
        offers.get("priceCurrency")
    )

    price_toman = None

    if price is not None and currency == "IRR":
        try:
            price_toman = float(price) / 10
        except (ValueError, TypeError):
            pass

    specifications = extract_specifications(soup)
    reviews = extract_reviews(soup)

    title = (
        product.get("name")
        or clean_text(soup.select_one("h1"))
    )

    return {
        "product_id": product_id,
        "url": url,
        "title": title,
        "brand": brand,
        "description": product.get("description"),
        "price": price,
        "price_currency": currency,
        "price_toman": price_toman,
        "rating": rating.get("ratingValue"),
        "review_count": rating.get("reviewCount"),
        "specifications": specifications,
        "reviews": reviews
    }


# ==========================================
# خواندن آدرس محصولات
# ==========================================

def read_product_urls():
    if not URLS_FILE.exists():
        raise FileNotFoundError(
            f"فایل آدرس‌ها پیدا نشد: {URLS_FILE}"
        )

    with open(URLS_FILE, "r", encoding="utf-8") as file:
        urls = [
            line.strip()
            for line in file
            if line.strip()
        ]

    # حذف آدرس‌های تکراری
    urls = list(dict.fromkeys(urls))

    return urls[:TEST_LIMIT]


# ==========================================
# ذخیره اطلاعات محصول در TXT
# ==========================================

def save_product_as_txt(data):
    DOCUMENTS_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    product_id = data["product_id"]
    filename = f"product_{product_id}.txt"

    save_path = DOCUMENTS_DIR / filename

    with open(
        save_path,
        "w",
        encoding="utf-8"
    ) as file:

        file.write(f"عنوان محصول: {data['title'] or 'نامشخص'}\n")
        file.write(f"شناسه محصول: {product_id}\n")
        file.write(f"برند: {data['brand'] or 'نامشخص'}\n")

        file.write("\n========== قیمت ==========\n")

        if data["price_toman"] is not None:
            file.write(
                f"قیمت به تومان: {data['price_toman']:,.0f}\n"
            )
        elif data["price"] is not None:
            file.write(
                f"قیمت: {data['price']} {data['price_currency'] or ''}\n"
            )
        else:
            file.write("قیمت: نامشخص\n")

        file.write("\n========== توضیحات ==========\n")
        file.write(
            str(data["description"] or "توضیحاتی ثبت نشده است.")
            + "\n"
        )

        file.write("\n========== مشخصات فنی ==========\n")

        for group_name, items in data["specifications"].items():
            file.write(f"\n{group_name}:\n")

            for item in items:
                file.write(
                    f"- {item['name']}: {item['value']}\n"
                )

        file.write("\n========== اطلاعات امتیازدهی ==========\n")
        file.write(f"امتیاز: {data['rating'] or 'نامشخص'}\n")
        file.write(
            f"تعداد امتیازها: {data['review_count'] or 'نامشخص'}\n"
        )

        file.write("\n========== نظرات کاربران ==========\n")

        if data["reviews"]:
            for index, review in enumerate(data["reviews"], start=1):
                file.write(f"\nنظر شماره {index}\n")
                file.write(
                    f"نام کاربر: {review['user_name'] or 'نامشخص'}\n"
                )
                file.write(
                    f"تاریخ: {review['date'] or 'نامشخص'}\n"
                )
                file.write(
                    f"نظر: {review['text'] or 'متنی ثبت نشده است.'}\n"
                )
        else:
            file.write("نظری در محتوای دریافت‌شده پیدا نشد.\n")

        file.write("\n========== آدرس محصول ==========\n")
        file.write(data["url"] + "\n")

    return save_path


# ==========================================
# اجرای کراولر
# ==========================================

async def main():
    urls = read_product_urls()

    if not urls:
        print("هیچ آدرسی برای کراول پیدا نشد.")
        return

    print(f"تعداد محصولات انتخاب‌شده: {len(urls)}")

    DOCUMENTS_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    config = Configuration(
        storage_dir=str(STORAGE_DIR)
    )

    concurrency_settings = ConcurrencySettings(
        min_concurrency=1,
        max_concurrency=2,
        desired_concurrency=2,
        max_tasks_per_minute=10
    )

    request_queue = await RequestQueue.open(
        configuration=config
    )

    request_manager = ThrottlingRequestManager(
        inner=request_queue,
        domains=["kalatik.com"],
        request_manager_opener=RequestQueue.open
    )

    crawler = BeautifulSoupCrawler(
        configuration=config,
        request_manager=request_manager,
        max_requests_per_crawl=len(urls),
        max_request_retries=1,
        max_crawl_depth=0,
        concurrency_settings=concurrency_settings,
        respect_robots_txt_file=True,
        retry_on_blocked=False
    )

    saved_products = []
    failed_urls = []
    skipped_urls = []

    @crawler.failed_request_handler
    async def failed_handler(
        context: BasicCrawlingContext,
        error: Exception
    ):
        failed_urls.append(context.request.url)

        print("\nخطا در دریافت محصول:")
        print(context.request.url)
        print("علت:", error)

    @crawler.router.default_handler
    async def request_handler(
        context: BeautifulSoupCrawlingContext
    ):
        print("\nدر حال استخراج محصول:")
        print(context.request.url)

        product_info = extract_product(
            context.soup,
            context.request.url
        )

        if not product_info["title"]:
            skipped_urls.append(context.request.url)
            print("عنوان محصول پیدا نشد؛ فایل ذخیره نشد.")
            return

        save_path = save_product_as_txt(product_info)

        saved_products.append(product_info)

        total_specs = sum(
            len(items)
            for items in product_info["specifications"].values()
        )

        print("\nمحصول با موفقیت ذخیره شد!")
        print("عنوان:", product_info["title"])
        print("تعداد مشخصات:", total_specs)
        print("تعداد نظرات:", len(product_info["reviews"]))
        print("فایل:", save_path.name)

    print("\nشروع فرآیند کراول...")

    await crawler.run(urls)

    failed_file = BASE_DIR / "failed_urls.txt"
    with open(failed_file, "w", encoding="utf-8") as file:
        for url in failed_urls:
            file.write(url + "\n")

    skipped_file = BASE_DIR / "skipped_urls.txt"
    with open(skipped_file, "w", encoding="utf-8") as file:
        for url in skipped_urls:
            file.write(url + "\n")

    print("\n========== پایان کراول ==========")
    print("تعداد محصولات ذخیره‌شده:", len(saved_products))
    print("تعداد درخواست‌های ناموفق:", len(failed_urls))
    print("تعداد صفحات بدون عنوان (ذخیره‌نشده):", len(skipped_urls))
    print("مسیر ذخیره فایل‌ها:", DOCUMENTS_DIR)
    print("فایل آدرس‌های ناموفق:", failed_file)
    print("فایل آدرس‌های بدون عنوان:", skipped_file)


if __name__ == "__main__":
    asyncio.run(main())