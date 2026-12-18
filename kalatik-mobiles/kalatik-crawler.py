
import asyncio
import json
import os
import re

from crawlee.crawlers import (
    BeautifulSoupCrawler,
    BeautifulSoupCrawlingContext
)
from crawlee.configuration import Configuration


PRODUCT_URL = (
    "https://kalatik.com/product/49759/"
    "%DA%AF%D9%88%D8%B4%DB%8C-%D9%85%D9%88%D8%A8%D8%A7%DB%8C%D9%84-"
    "%D8%B4%DB%8C%D8%A7%D8%A6%D9%88%D9%85%DB%8C-Redmi-Note-15-Pro-"
    "%D8%AF%D9%88-%D8%B3%DB%8C%D9%85-%DA%A9%D8%A7%D8%B1%D8%AA-"
    "%D8%B8%D8%B1%D9%81%DB%8C%D8%AA-256-8-%DA%AF%DB%8C%DA%AF%D8%A7%D8%A8%D8%A7%DB%8C%D8%AA"
)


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
        r"/product/(\d+)/",
        url
    )

    product_id = (
        product_id_match.group(1)
        if product_id_match
        else "unknown"
    )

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

    images = product.get("image", [])

    if isinstance(images, str):
        images = [images]

    rating = product.get("aggregateRating", {}) or {}

    offers = product.get("offers", {}) or {}

    if isinstance(offers, list):
        offers = offers[0] if offers else {}

    nested_offer = offers.get("offers", {})

    if isinstance(nested_offer, list):
        nested_offer = (
            nested_offer[0]
            if nested_offer
            else {}
        )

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
        price_toman = float(price) / 10

    specifications = extract_specifications(soup)

    reviews = extract_reviews(soup)

    return {
        "product_id": product_id,
        "sku": product.get("sku"),
        "mpn": product.get("mpn"),
        "url": url,
        "title": (
            product.get("name")
            or clean_text(soup.select_one("h1"))
        ),
        "brand": brand,
        "description": product.get("description"),
        "images": images,
        "price": price,
        "price_currency": currency,
        "price_toman": price_toman,
        "rating": rating.get("ratingValue"),
        "review_count": rating.get("reviewCount"),
        "availability": nested_offer.get(
            "availability",
            offers.get("availability")
        ),
        "item_condition": nested_offer.get(
            "itemCondition",
            offers.get("itemCondition")
        ),
        "seller": (
            nested_offer.get("seller", {}).get("name")
            if isinstance(nested_offer.get("seller"), dict)
            else None
        ),
        "specifications": specifications,
        "reviews": reviews
    }


async def main():
    storage_path = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "crawlee_storage"
    )

    config = Configuration(
        storage_dir=storage_path
    )

    crawler = BeautifulSoupCrawler(
        configuration=config,
        max_requests_per_crawl=1,
        max_request_retries=0,
        max_crawl_depth=0,
        respect_robots_txt_file=True,
        retry_on_blocked=False
    )

    extracted_data = []

    @crawler.router.default_handler
    async def request_handler(
        context: BeautifulSoupCrawlingContext
    ):
        print("Receiving product page...")

        product_info = extract_product(
            context.soup,
            context.request.url
        )

        extracted_data.append(product_info)

        total_specs = sum(
            len(items)
            for items in product_info["specifications"].values()
        )

        print("\nProduct extracted successfully!")
        print("Title:", product_info["title"])
        print("Specifications found:", total_specs)
        print("Reviews found:", len(product_info["reviews"]))

    await crawler.run([PRODUCT_URL])

    if not extracted_data:
        print("No product data was extracted.")
        return

    data = extracted_data[0]

    safe_name = re.sub(
        r'[\\/:*?"<>|]',
        "",
        data["title"] or "product"
    )

    filename = (
        f"{safe_name}_{data['product_id']}.json"
    )

    save_path = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        filename
    )

    with open(
        save_path,
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(
            data,
            file,
            ensure_ascii=False,
            indent=4
        )

    total_specs = sum(
        len(items)
        for items in data["specifications"].values()
    )

    print("\nCrawling completed successfully!")
    print("File saved:", save_path)
    print("Total specifications:", total_specs)
    print("Total reviews:", len(data["reviews"]))


if __name__ == "__main__":
    asyncio.run(main())
