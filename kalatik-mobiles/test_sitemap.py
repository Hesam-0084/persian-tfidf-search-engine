
import requests
import xml.etree.ElementTree as ET
from pathlib import Path

OUTPUT_FILE = Path(__file__).parent / "mobile_urls.txt"

SITEMAP_URL = "https://kalatik.com/sitemap/0/sitemap_products_1.xml"
MAX_PRODUCTS = 130


def get_product_urls():
    print("در حال دریافت Sitemap کالاتیک...")

    response = requests.get(
        SITEMAP_URL,
        headers={"User-Agent": "Mozilla/5.0"},
        timeout=30
    )
    response.raise_for_status()

    root = ET.fromstring(response.content)

    product_urls = []

    for loc in root.iter():
        if loc.tag.endswith("loc") and loc.text:
            url = loc.text.strip()

            if "/product/" in url:
                product_urls.append(url)

    return list(dict.fromkeys(product_urls))


def filter_mobile_phones(urls):
    mobile_urls = []

    for url in urls:
        if "/گوشی-موبایل-" in url:
            mobile_urls.append(url)

    return mobile_urls


def save_urls(urls):
    selected_urls = urls[:MAX_PRODUCTS]

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        for url in selected_urls:
            file.write(url + "\n")

    print(f"\nتعداد آدرس‌های ذخیره‌شده: {len(selected_urls)}")
    print(f"مسیر فایل: {OUTPUT_FILE}")

if __name__ == "__main__":
    try:
        all_urls = get_product_urls()
        mobile_urls = filter_mobile_phones(all_urls)

        print(f"\nتعداد کل محصولات: {len(all_urls)}")
        print(f"تعداد گوشی‌های شناسایی‌شده: {len(mobile_urls)}")

        if len(mobile_urls) < MAX_PRODUCTS:
            print("تعداد محصولات شناسایی‌شده برای انتخاب کافی نیست.")
        else:
            save_urls(mobile_urls)

    except requests.RequestException as error:
        print("خطا در دریافت Sitemap:", error)

    except ET.ParseError as error:
        print("خطا در خواندن XML:", error)
