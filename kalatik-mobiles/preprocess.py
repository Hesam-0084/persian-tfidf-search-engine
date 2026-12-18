import re
from pathlib import Path


# کلمات ایست (Stop Words) پرکاربرد و صرفاً دستوری در زبان فارسی
PERSIAN_STOPWORDS = {
    "و", "در", "به", "از", "که", "این", "است", "را", "با", "برای",
    "تا", "بر", "یا", "هم", "آن", "نیز", "های", "ها", "می", "شود",
    "شده", "هست", "بود", "شد", "اما", "اگر", "پس", "چون", "زیرا",
    "همه", "هیچ", "هر", "خود", "وی", "او", "ما", "شما", "آنها",
    "ایشان", "یک", "دو", "سه", "چند", "روی", "زیر", "بین", "پیش",
    "بعد", "قبل", "ولی", "حتی", "فقط", "خیلی", "بسیار", "دیگر",
    "عنوان", "محصول", "شناسه", "مشخصات", "فنی", "توضیحات", "نظرات",
    "کاربران", "اطلاعات", "امتیازدهی", "آدرس", "نامشخص",
}

# جدول تبدیل حروف عربی و ارقام فارسی/عربی به شکل استاندارد
CHAR_TRANSLATION_TABLE = str.maketrans({
    "ي": "ی",
    "ى": "ی",
    "ك": "ک",
    "ة": "ه",
    "أ": "ا",
    "إ": "ا",
    "ؤ": "و",
    "۰": "0", "۱": "1", "۲": "2", "۳": "3", "۴": "4",
    "۵": "5", "۶": "6", "۷": "7", "۸": "8", "۹": "9",
    "٠": "0", "١": "1", "٢": "2", "٣": "3", "٤": "4",
    "٥": "5", "٦": "6", "٧": "7", "٨": "8", "٩": "9",
})

# حذف اعراب عربی و خط کشیدگی (ـ)
DIACRITICS_PATTERN = re.compile(r"[\u064b-\u065f\u0670\u0640]")

# حذف آدرس‌های اینترنتی
URL_PATTERN = re.compile(r"https?://\S+")

# نگه داشتن فقط حروف فارسی، حروف انگلیسی، اعداد و فاصله
NON_WORD_PATTERN = re.compile(
    r"[^\u0621\u0622\u0626\u0627-\u063a\u0641-\u064a\u067e\u0686\u0698\u06a9\u06af\u06cc a-z0-9\s]"
)


def normalize_text(text: str) -> str:
    """نرمال‌سازی متن فارسی و انگلیسی پیش از توکن‌سازی."""
    if not text:
        return ""

    # ۱. حذف لینک‌ها
    text = URL_PATTERN.sub(" ", text)

    # ۲. یکسان‌سازی حروف عربی و اعداد
    text = text.translate(CHAR_TRANSLATION_TABLE)

    # ۳. حذف اعراب و کشیدگی
    text = DIACRITICS_PATTERN.sub("", text)

    # ۴. تبدیل نیم‌فاصله به فاصله معمولی
    text = text.replace("\u200c", " ")

    # ۵. کوچک‌سازی حروف انگلیسی
    text = text.lower()

    # ۶. حذف علائم نگارشی و کاراکترهای اضافی
    text = NON_WORD_PATTERN.sub(" ", text)

    # ۷. یکسان‌سازی فاصله‌های متعدد
    text = re.sub(r"\s+", " ", text).strip()

    return text


def tokenize(text: str, remove_stopwords: bool = True) -> list[str]:
    """تبدیل متن به فهرست توکن‌های نرمال‌سازی‌شده."""
    normalized = normalize_text(text)
    if not normalized:
        return []

    tokens = normalized.split()

    cleaned_tokens = []
    for token in tokens:
        if remove_stopwords and token in PERSIAN_STOPWORDS:
            continue

        # حذف کاراکترهای تکی غیرعددی (مثل حروف جاافتاده) اما حفظ اعداد تکی مثل 8 یا 4
        if len(token) == 1 and not token.isdigit():
            continue

        cleaned_tokens.append(token)

    return cleaned_tokens


if __name__ == "__main__":
    # آزمایش سریع روی یک عبارت جست‌وجوی نمونه
    sample_query = "گوشی موبایل سامسونگ با باتری ۶۵۰۰ میلی‌آمپر و دوربین 200 مگاپیکسل!"
    print("کوئری اصلی:", sample_query)
    print("توکن‌های کوئری:", tokenize(sample_query))

    # آزمایش سریع روی اولین فایل موجود در پوشه documents
    docs_dir = Path(__file__).parent / "documents"
    sample_files = sorted(docs_dir.glob("*.txt"))

    if sample_files:
        first_file = sample_files[0]
        content = first_file.read_text(encoding="utf-8")
        tokens = tokenize(content)
        print(f"\nآزمایش روی فایل: {first_file.name}")
        print(f"تعداد کل توکن‌ها: {len(tokens)}")
        print("۳۰ توکن اول:", tokens[:30])