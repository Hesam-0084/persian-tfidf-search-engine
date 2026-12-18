# سیستم بازیابی اطلاعات متنی با TF-IDF (فروشگاه پوشاک وب‌پوش)

این پروژه به عنوان تمرین دوم درس **بازیابی اطلاعات (Information Retrieval)** پیاده‌سازی شده است. در بخش اول، اطلاعات **۱۳۰ محصول واقعی** از دسته‌بندی شلوار جین سایت **وب‌پوش (webpoosh.com)** با کتابخانه Crawlee استخراج شده و در بخش دوم، یک موتور جست‌وجوی فارسی مبتنی بر **TF-IDF** و **Cosine Similarity** به‌صورت دستی (بدون scikit-learn) ساخته شده است.

## ۱. ساختار پروژه (Homework2)
- `collect_urls.py`: استخراج آدرس‌های یکتا و مجاز محصولات از صفحه دسته‌بندی
- `product_urls.txt`: فهرست ۱۳۰ آدرس یکتای محصول
- `crawl.py`: کراولر اصلی با Crawlee (BeautifulSoupCrawler + HttpxHttpClient)
- `preprocess.py`: نرمال‌سازی متن فارسی، توکن‌سازی و حذف Stop Words
- `indexer.py`: ساخت Vocabulary با ترتیب ثابت، محاسبه DF/IDF و تولید بردارهای TF-IDF
- `search.py`: موتور جست‌وجو با Cosine Similarity و Dot Product
- `main.py`: منوی تعاملی برنامه و تولید خودکار results.txt
- `documents/`: ۱۳۰ فایل متنی فارسی استخراج‌شده (product_<ID>.txt)
- `index/words.txt`: واژگان مرتب‌شده (۵۵۷ کلمه) همراه با مقدار DF
- `index/vectors.json`: بردارهای TF-IDF تمام اسناد
- `results.txt`: نتایج ۵ کوئری نمونه
- `README.md`: مستندات و گزارش فنی پروژه

## ۲. پیش‌نیازها و نحوه اجرا
کتابخانه‌های مورد نیاز: `crawlee[httpx]`، `requests`، `beautifulsoup4`، `numpy` (Python 3.12+)

1. استخراج آدرس‌ها و اجرای کراولر (تعداد محصولات از متغیر `MAX_PRODUCTS` در `crawl.py` قابل تنظیم است):
   `python collect_urls.py`
   `python crawl.py`
2. ساخت یا بازسازی نمایه TF-IDF:
   `python indexer.py`
3. اجرای منوی تعاملی جست‌وجو:
   `python main.py`
4. تولید خودکار فایل `results.txt` برای ۵ کوئری نمونه:
   `python main.py --generate-results`

## ۳. گزارش کوتاه فنی
### الف) روش کراول و رعایت قوانین سایت
- فایل `robots.txt` سایت `webpoosh.com` بررسی شد؛ مسیرهای `/category/` و `/products/` مجاز بوده و مسیرهای ممنوع (مثل `/products/*/show`) فیلتر شدند.
- کراولر با `BeautifulSoupCrawler` و `HttpxHttpClient`، فعال بودن `respect_robots_txt_file=True` و کنترل سرعت (`max_concurrency=2` و `max_tasks_per_minute=20`) پیاده‌سازی شده است.
- اطلاعات هر محصول (عنوان، شناسه، دسته‌بندی، قیمت، وضعیت موجودی، امتیاز، رنگ، سایزها، توضیحات و مشخصات) از ترکیب JSON-LD و HTML استخراج و در ۱۳۰ فایل مستقل در `documents/` ذخیره شد.

### ب) نرمال‌سازی متن فارسی (`preprocess.py`)
- یکسان‌سازی حروف عربی به فارسی (`ي`/`ى`/`ئ` به `ی`، `ك` به `ک`، `ة`/`ۀ` به `ه`) و تبدیل اعداد فارسی/عربی به انگلیسی.
- حذف اعراب و کشیدگی (برای یکسان‌سازی کلماتی مثل «استِریت» و «استریت»)، تبدیل نیم‌فاصله به فاصله، حذف URL و علائم نگارشی و حذف Stop Words فارسی و برچسب‌های قالب فایل.

### ج) مدل TF-IDF و محاسبه شباهت (`indexer.py` و `search.py`)
- تمام فایل‌های `documents/` به‌صورت پویا خوانده شده و ۵۵۷ کلمه یکتا با ترتیب الفبایی ثابت در `index/words.txt` ذخیره می‌شوند.
- فراوانی نسبی: `TF(t, d) = Count(t, d) / TotalWords(d)`
- لگاریتم طبیعی: `IDF(t) = ln(N / DF(t))`
- وزن نهایی: `TF-IDF(t, d) = TF(t, d) * IDF(t)`
- محاسبه شباهت با Cosine Similarity (امتیاز تکمیلی): `Cosine(Q, D) = (Q . D) / (||Q|| * ||D||)` و حذف اسناد با امتیاز صفر و نمایش حداکثر ۵ نتیجه برتر.
