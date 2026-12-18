import argparse
import sys
from pathlib import Path

from indexer import build_index
from search import SearchEngine, format_results

sys.stdout.reconfigure(encoding="utf-8")

RESULTS_FILE = Path("results.txt")

SAMPLE_QUERIES = [
    "شلوار جین کارگو",
    "شلوار جین بوت کات",
    "شلوار جین مام استایل",
    "شلوار جین واید لگ",
    "شلوار جین استریت فیت سایز 32",
]


def generate_sample_results(engine: SearchEngine) -> None:
    """اجرای ۵ کوئری متنوع و ذخیره نتایج در فایل results.txt."""
    blocks = []
    for query in SAMPLE_QUERIES:
        results = engine.search(query, top_k=5, method="cosine")
        blocks.append(format_results(query, results))

    output_text = ("\n" + "=" * 60 + "\n").join(blocks) + "\n"
    RESULTS_FILE.write_text(output_text, encoding="utf-8")
    print(f"نتایج {len(SAMPLE_QUERIES)} کوئری با موفقیت در {RESULTS_FILE} ذخیره شد.")


def ensure_index_ready() -> SearchEngine:
    """در صورت نبودن فایل‌های نمایه، ابتدا نمایه را می‌سازد و سپس موتور جست‌وجو را بارگذاری می‌کند."""
    try:
        return SearchEngine()
    except FileNotFoundError:
        print("فایل‌های نمایه پیدا نشدند؛ در حال ساخت نمایه...")
        build_index()
        return SearchEngine()


def interactive_menu() -> None:
    """منوی تعاملی برای کار با سیستم بازیابی اطلاعات."""
    engine = ensure_index_ready()

    while True:
        print("\n" + "=" * 55)
        print("سیستم بازیابی اطلاعات پوشاک وب‌پوش (TF-IDF + Cosine)")
        print("=" * 55)
        print("1. جست‌وجوی تعاملی (وارد کردن Query)")
        print("2. بازسازی نمایه (اجرای مجدد indexer.py)")
        print("3. اجرای ۵ کوئری نمونه و ذخیره در results.txt")
        print("4. خروج")

        choice = input("انتخاب شما (1-4): ").strip()

        if choice == "1":
            query = input("عبارت جست‌وجو را وارد کنید: ").strip()
            if not query:
                print("عبارت جست‌وجو نمی‌تواند خالی باشد.")
                continue
            results = engine.search(query, top_k=5, method="cosine")
            print("\n" + format_results(query, results))

        elif choice == "2":
            stats = build_index()
            engine = SearchEngine()
            print(
                f"نمایه با موفقیت بازسازی شد "
                f"({stats['num_documents']} سند، {stats['vocab_size']} واژه)."
            )

        elif choice == "3":
            generate_sample_results(engine)

        elif choice == "4":
            print("خروج از برنامه.")
            break

        else:
            print("گزینه نامعتبر است؛ لطفاً عددی بین 1 تا 4 وارد کنید.")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="سیستم بازیابی اطلاعات مبتنی بر TF-IDF برای محصولات وب‌پوش"
    )
    parser.add_argument(
        "--generate-results",
        action="store_true",
        help="اجرای خودکار ۵ کوئری نمونه و ذخیره خروجی در results.txt",
    )
    args = parser.parse_args()

    if args.generate_results:
        engine = ensure_index_ready()
        generate_sample_results(engine)
    else:
        interactive_menu()


if __name__ == "__main__":
    main()
