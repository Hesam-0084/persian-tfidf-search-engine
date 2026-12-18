<div align="right" dir="rtl">

[English](./README.md) | **فارسی**

# موتور جست‌وجوی فارسی با TF-IDF و کراولر وب (پیاده‌سازی از صفر)

دو سیستم کامل **بازیابی اطلاعات (Information Retrieval)** پیاده‌سازی‌شده به زبان پایتون و کاملاً از صفر (بدون استفاده از `scikit-learn`)؛ شامل استخراج داده از فروشگاه‌های واقعی فارسی با کتابخانه **Crawlee** (با رعایت `robots.txt`)، نرمال‌سازی متن فارسی، نمایه‌سازی برداری TF-IDF و جست‌وجو با شباهت کسینوسی (Cosine Similarity).

## زیرپروژه‌های موجود

| پوشه | منبع داده | تعداد اسناد | اندازه واژگان | ویژگی‌ها |
|---|---|---|---|---|
| `kalatik-mobiles/` | فروشگاه موبایل کالاتیک | ۱۲۴ محصول | ۲,۰۳۵ کلمه یکتا | استخراج از Sitemap، کراولر Crawlee، نرمال‌سازی فارسی، TF-IDF و Cosine Similarity |
| `webpoosh-clothing/` | فروشگاه پوشاک وب‌پوش | ۱۳۰ محصول | ۵۵۷ کلمه یکتا | استخراج ترکیبی JSON-LD و HTML، رعایت `robots.txt`، TF-IDF و Cosine Similarity |

## ویژگی‌های فنی کلیدی

- **کراولر استاندارد:** پیاده‌سازی با `crawlee` همراه با کنترل همزمانی، محدودیت نرخ درخواست و رعایت قوانین `robots.txt`.
- **پیش‌پردازش و نرمال‌سازی متن فارسی (`preprocess.py`):** یکسان‌سازی حروف عربی به فارسی (`ي/ى/ئ ← ی`، `ك ← ک`)، تبدیل ارقام فارسی/عربی، حذف اعراب و کشیدگی، مدیریت نیم‌فاصله و حذف کلمات توقف (Stop Words).
- **پیاده‌سازی دستی TF-IDF و شباهت کسینوسی (`indexer.py` و `search.py`):**
  - `TF(t, d) = Count(t, d) / TotalWords(d)`
  - `IDF(t) = ln(N / DF(t))`
  - `Cosine(Q, D) = (Q · D) / (||Q|| × ||D||)`

## پیش‌نیازها و اجرا

نیازمند **Python 3.12+**:

```bash
pip install "crawlee[httpx]" requests beautifulsoup4 numpy
```

### اجرای موتور جست‌وجوی کالاتیک
```bash
cd kalatik-mobiles
python indexer.py
python main.py
```

### اجرای موتور جست‌وجوی وب‌پوش
```bash
cd webpoosh-clothing
python indexer.py
python main.py
```

</div>
