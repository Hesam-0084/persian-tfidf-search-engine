import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

# نگاشت حروف عربی به فارسی و اعداد فارسی/عربی به انگلیسی
CHAR_MAP = str.maketrans({
    "ي": "ی",
    "ى": "ی",
    "ئ": "ی",
    "ك": "ک",
    "ة": "ه",
    "ۀ": "ه",
    "أ": "ا",
    "إ": "ا",
    "ؤ": "و",
    "۰": "0", "۱": "1", "۲": "2", "۳": "3", "۴": "4",
    "۵": "5", "۶": "6", "۷": "7", "۸": "8", "۹": "9",
    "٠": "0", "١": "1", "٢": "2", "٣": "3", "٤": "4",
    "٥": "5", "٦": "6", "٧": "7", "٨": "8", "٩": "9",
})

# الگوی حذف اعراب (فتحه، کسره، ضمه، تشدید و...) و کشیدگی (ـ)
DIACRITICS_RE = re.compile(r"[\u064B-\u065F\u0670\u0640]")
URL_RE = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)
# نگه داشتن فقط حروف فارسی، حروف انگلیسی و اعداد
NON_WORD_RE = re.compile(r"[^\u0600-\u06FFa-zA-Z0-9\s]")

# کلمات توقف (Stop Words) فارسی + برچسب‌های ثابت قالب فایل‌های متنی
STOP_WORDS = {
    # کلمات توقف فارسی
    "و", "در", "به", "از", "که", "می", "این", "است", "را", "با", "های",
    "برای", "آن", "یک", "شود", "شده", "خود", "ها", "کرد", "شد", "تا",
    "کند", "بر", "بود", "گفت", "نیز", "وی", "هم", "کنند", "دارد", "ما",
    "کرده", "یا", "اما", "باید", "اند", "هر", "خواهد", "او", "مورد",
    "آنها", "باشد", "دیگر", "مردم", "نمی", "بین", "پیش", "پس", "اگر",
    "همه", "یکی", "هستند", "من", "نمود", "تنها", "بیش", "تر", "ترین",
    "شما", "چه", "نیست", "هایش", "هایم", "توسط", "همین", "چند", "بسیار",
    "روی", "کند", "کنید", "نکنید", "ندهید", "بشویید", "نچلانید", "قبل",
    "مدت", "طولانی", "معرض", "مستقیم", "ثبت", "نشده", "نظری", "دارای",
    # برچسب‌های قالب فایل محصول
    "product", "id", "title", "category", "price", "availability",
    "rating", "url", "description", "specifications", "reviews",
}


def normalize_text(text: str) -> str:
    """نرمال‌سازی کامل متن فارسی و انگلیسی."""
    if not text:
        return ""
    # ۱. حذف آدرس‌های اینترنتی
    text = URL_RE.sub(" ", text)
    # ۲. کوچک‌سازی حروف انگلیسی
    text = text.lower()
    # ۳. یکسان‌سازی حروف عربی به فارسی و اعداد به انگلیسی
    text = text.translate(CHAR_MAP)
    # ۴. حذف اعراب و کشیدگی
    text = DIACRITICS_RE.sub("", text)
    # ۵. تبدیل نیم‌فاصله به فاصله معمولی برای یکدستی جست‌وجو
    text = text.replace("\u200c", " ")
    # ۶. حذف علائم نگارشی و کاراکترهای غیرمتنی
    text = NON_WORD_RE.sub(" ", text)
    # ۷. یکسان‌سازی فاصله‌های اضافی
    text = re.sub(r"\s+", " ", text).strip()
    return text


def tokenize(text: str) -> list[str]:
    """نرمال‌سازی متن، جداسازی کلمات و حذف Stop Words."""
    normalized = normalize_text(text)
    tokens = []
    for word in normalized.split():
        if word in STOP_WORDS:
            continue
        if len(word) <= 1 and not word.isdigit():
            continue
        tokens.append(word)
    return tokens


if __name__ == "__main__":
    sample_query = "شلوار جین استِریت فیت طوسی سایز ۳۲"
    print("Query اصلی:", sample_query)
    print("توکن‌های Query:", tokenize(sample_query))

    docs = sorted(Path("documents").glob("*.txt"))
    if docs:
        sample_doc = docs[0]
        raw = sample_doc.read_text(encoding="utf-8")
        tokens = tokenize(raw)
        print(f"\nسند نمونه: {sample_doc.name}")
        print(f"تعداد کل توکن‌ها: {len(tokens)}")
        print("۲۰ توکن اول:", tokens[:20])
