import sys
import json
import re
import requests
from bs4 import BeautifulSoup

sys.stdout.reconfigure(encoding="utf-8")

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}


def main():
    with open("product_urls.txt", "r", encoding="utf-8") as f:
        sample_url = f.readline().strip()

    print(f"Sample URL: {sample_url}")
    resp = requests.get(sample_url, headers=HEADERS, timeout=20)
    print(f"Status Code: {resp.status_code}")
    soup = BeautifulSoup(resp.text, "html.parser")

    print("\n" + "=" * 60)
    print("1) <title> و <h1>")
    print("=" * 60)
    print("Title:", soup.title.get_text(strip=True) if soup.title else "ندارد")
    for i, h1 in enumerate(soup.find_all("h1"), 1):
        print(f"H1[{i}] (class={h1.get('class')}):", h1.get_text(" ", strip=True))

    print("\n" + "=" * 60)
    print("2) JSON-LD (<script type='application/ld+json'>)")
    print("=" * 60)
    ld_scripts = soup.find_all("script", type="application/ld+json")
    print(f"تعداد بلوک JSON-LD: {len(ld_scripts)}")
    for idx, sc in enumerate(ld_scripts, 1):
        raw = (sc.string or sc.get_text() or "").strip()
        print(f"\n--- JSON-LD #{idx} ---")
        try:
            data = json.loads(raw)
            print(json.dumps(data, ensure_ascii=False, indent=2)[:2000])
        except Exception as e:
            print("خطا در پارس JSON:", e)
            print(raw[:1000])

    print("\n" + "=" * 60)
    print("3) Meta Tags مهم (product / og / description)")
    print("=" * 60)
    for m in soup.find_all("meta"):
        name = m.get("name") or m.get("property") or ""
        if any(k in name.lower() for k in ["product", "price", "description", "og:title", "availability"]):
            print(f"{name}: {m.get('content')}")

    print("\n" + "=" * 60)
    print("4) Breadcrumb (مسیر دسته‌بندی)")
    print("=" * 60)
    for el in soup.find_all(class_=re.compile(r"bread", re.I)):
        print(f"<{el.name} class={el.get('class')}>:", el.get_text(" > ", strip=True)[:300])

    print("\n" + "=" * 60)
    print("5) جدول‌ها و بخش‌های مشخصات/توضیحات/نظرات")
    print("=" * 60)
    tables = soup.find_all("table")
    print(f"تعداد تگ <table>: {len(tables)}")
    for i, tbl in enumerate(tables[:3], 1):
        print(f"--- Table #{i} (class={tbl.get('class')}) ---")
        for tr in tbl.find_all("tr")[:10]:
            cells = [c.get_text(" ", strip=True) for c in tr.find_all(["th", "td"])]
            if cells:
                print("  |", " : ".join(cells))

    keywords = ["price", "desc", "spec", "feature", "detail", "attr", "prop", "comment", "review", "size", "color", "brand"]
    printed = set()
    print("\n--- نمونه کلاس‌های مرتبط ---")
    for el in soup.find_all(class_=True):
        cls_str = " ".join(el.get("class", []))
        if any(k in cls_str.lower() for k in keywords) and cls_str not in printed:
            text = el.get_text(" ", strip=True)
            if 2 <= len(text) <= 400:
                printed.add(cls_str)
                print(f"<{el.name} class='{cls_str}'> => {text[:220]}")
                if len(printed) >= 25:
                    break


if __name__ == "__main__":
    main()
