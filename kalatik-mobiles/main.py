import sys
from pathlib import Path

from indexer import build_index
from search import (
    VECTORS_FILE,
    WORDS_FILE,
    format_search_output,
    load_index,
    search_documents,
)


# ==========================================
# مسیرها و کوئری‌های پیش‌فرض
# ==========================================

BASE_DIR = Path(__file__).parent
RESULTS_FILE = BASE_DIR / "results.txt"

SAMPLE_QUERIES = [
    "گوشی سامسونگ با دوربین قوی و 5G",
    "گوشی شیائومی با حافظه 256 و رم 12",
    "گوشی اپل آیفون دو سیم کارت",
    "گوشی دکمه‌ای ساده هانوفر",
    "گوشی با باتری 5000 و شارژ سریع",
]


# ==========================================
# توابع کمکی
# ==========================================

def ensure_index_exists() -> None:
    """اطمینان از وجود فایل‌های نمایه پیش از انجام جست‌وجو."""
    if not WORDS_FILE.exists() or not VECTORS_FILE.exists():
        print("فایل‌های نمایه پیدا نشدند. در حال ساخت نمایه...")
        build_index()


def generate_sample_results(metric: str = "cosine", top_k: int = 5) -> None:
    """اجرای کوئری‌های نمونه و ذخیره نتایج آن‌ها در فایل results.txt."""
    ensure_index_exists()
    index_data = load_index()

    blocks = []
    for query in SAMPLE_QUERIES:
        response = search_documents(
            query=query,
            index_data=index_data,
            top_k=top_k,
            metric=metric,
        )
        formatted = format_search_output(response)
        blocks.append(formatted)

    separator = "\n" + ("=" * 60) + "\n"
    full_output = separator.join(blocks) + "\n"

    with open(RESULTS_FILE, "w", encoding="utf-8") as file:
        file.write(full_output)

    print(f"نتایج {len(SAMPLE_QUERIES)} کوئری نمونه با موفقیت در فایل زیر ذخیره شد:")
    print(RESULTS_FILE)


def interactive_search(metric: str = "cosine", top_k: int = 5) -> None:
    """حالت جست‌وجوی تعاملی برای ورود کوئری توسط کاربر."""
    ensure_index_exists()
    index_data = load_index()

    print("\n--- حالت جست‌وجوی تعاملی ---")
    print("برای بازگشت به منوی اصلی، عبارت exit را وارد کنید.")

    while True:
        query = input("\nعبارت جست‌وجو را وارد کنید: ").strip()
        if not query or query.lower() == "exit":
            break

        response = search_documents(
            query=query,
            index_data=index_data,
            top_k=top_k,
            metric=metric,
        )
        formatted = format_search_output(response)
        print("\n" + formatted)

        save_choice = input("\nآیا این نتیجه به results.txt اضافه شود؟ (y/n): ").strip().lower()
        if save_choice == "y":
            with open(RESULTS_FILE, "a", encoding="utf-8") as file:
                file.write("\n" + ("=" * 60) + "\n")
                file.write(formatted + "\n")
            print("نتیجه به انتهای results.txt اضافه شد.")


# ==========================================
# منوی اصلی برنامه
# ==========================================

def main() -> None:
    # امکان تولید مستقیم results.txt از خط فرمان
    if "--generate-results" in sys.argv:
        generate_sample_results()
        return

    while True:
        print("\n==========================================")
        print("  سیستم بازیابی اطلاعات محصولات (TF-IDF)  ")
        print("==========================================")
        print("1. ساخت / بازسازی نمایه (words.txt و vectors.json)")
        print("2. جست‌وجوی تعاملی")
        print("3. اجرای کوئری‌های نمونه و ساخت results.txt")
        print("4. خروج")

        choice = input("\nشماره گزینه مورد نظر را وارد کنید: ").strip()

        if choice == "1":
            build_index()
        elif choice == "2":
            interactive_search()
        elif choice == "3":
            generate_sample_results()
        elif choice == "4":
            print("خروج از برنامه.")
            break
        else:
            print("گزینه نامعتبر است. لطفاً عددی بین 1 تا 4 وارد کنید.")


if __name__ == "__main__":
    main()