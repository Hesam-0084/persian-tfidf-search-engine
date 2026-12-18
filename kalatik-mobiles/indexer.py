import json
import math
from collections import Counter
from pathlib import Path

from preprocess import tokenize


# ==========================================
# مسیرهای پروژه
# ==========================================

BASE_DIR = Path(__file__).parent
DOCUMENTS_DIR = BASE_DIR / "documents"
INDEX_DIR = BASE_DIR / "index"
WORDS_FILE = INDEX_DIR / "words.txt"
VECTORS_FILE = INDEX_DIR / "vectors.json"


# ==========================================
# توابع استخراج فراداده و خواندن اسناد
# ==========================================

def extract_document_metadata(text: str, filename: str) -> tuple[str, str]:
    """استخراج عنوان و شناسه محصول از ابتدای فایل متنی سند."""
    title = filename
    product_id = Path(filename).stem

    for line in text.splitlines()[:10]:
        line = line.strip()
        if line.startswith("عنوان محصول:"):
            title = line.split("عنوان محصول:", 1)[1].strip()
        elif line.startswith("شناسه محصول:"):
            product_id = line.split("شناسه محصول:", 1)[1].strip()

    return product_id, title


def load_documents(documents_dir: Path) -> list[dict]:
    """خواندن و توکن‌سازی تمام فایل‌های متنی موجود در پوشه documents."""
    if not documents_dir.exists():
        raise FileNotFoundError(f"پوشه اسناد پیدا نشد: {documents_dir}")

    txt_files = sorted(documents_dir.glob("*.txt"))
    if not txt_files:
        raise ValueError(f"هیچ فایل متنی در پوشه پیدا نشد: {documents_dir}")

    documents = []
    for file_path in txt_files:
        text = file_path.read_text(encoding="utf-8")
        product_id, title = extract_document_metadata(text, file_path.name)
        tokens = tokenize(text)

        documents.append({
            "filename": file_path.name,
            "product_id": product_id,
            "title": title,
            "tokens": tokens,
        })

    return documents


# ==========================================
# ساخت Vocabulary و محاسبه DF / IDF / TF-IDF
# ==========================================

def build_vocabulary_and_df(documents: list[dict]) -> tuple[list[str], dict[str, int]]:
    """ساخت مجموعه واژگان یکتا (با ترتیب ثابت) و محاسبه Document Frequency هر واژه."""
    df_counts: dict[str, int] = {}

    for doc in documents:
        # هر کلمه در هر سند فقط یک بار در محاسبه DF شمرده می‌شود
        unique_tokens = set(doc["tokens"])
        for token in unique_tokens:
            df_counts[token] = df_counts.get(token, 0) + 1

    # مرتب‌سازی الفبایی برای ثابت ماندن ترتیب واژگان در کل سیستم
    vocabulary = sorted(df_counts.keys())
    return vocabulary, df_counts


def compute_idf(
    vocabulary: list[str],
    df_counts: dict[str, int],
    total_docs: int,
) -> dict[str, float]:
    """محاسبه وزن IDF با لگاریتم طبیعی: IDF(t) = ln(N / DF(t))."""
    idf_map: dict[str, float] = {}

    for word in vocabulary:
        df = df_counts[word]
        idf_map[word] = math.log(total_docs / df)

    return idf_map


def compute_tfidf_vector(
    tokens: list[str],
    vocabulary: list[str],
    idf_map: dict[str, float],
) -> list[float]:
    """ساخت بردار TF-IDF برای یک سند بر اساس فراوانی نسبی (Relative TF)."""
    total_tokens = len(tokens)
    if total_tokens == 0:
        return [0.0] * len(vocabulary)

    term_counts = Counter(tokens)
    vector = []

    for word in vocabulary:
        count = term_counts.get(word, 0)
        if count == 0:
            vector.append(0.0)
        else:
            tf = count / total_tokens
            tfidf = tf * idf_map[word]
            vector.append(round(tfidf, 6))

    return vector


# ==========================================
# ذخیره‌سازی خروجی‌ها
# ==========================================

def save_words_file(
    vocabulary: list[str],
    df_counts: dict[str, int],
    words_file: Path,
) -> None:
    """ذخیره واژگان و مقدار DF هر کلمه در فایل words.txt."""
    INDEX_DIR.mkdir(parents=True, exist_ok=True)

    with open(words_file, "w", encoding="utf-8") as file:
        for word in vocabulary:
            file.write(f"{word} {df_counts[word]}\n")


def save_vectors_file(
    total_docs: int,
    vocab_size: int,
    doc_vectors: list[dict],
    vectors_file: Path,
) -> None:
    """ذخیره بردارهای TF-IDF اسناد در فایل vectors.json."""
    INDEX_DIR.mkdir(parents=True, exist_ok=True)

    payload = {
        "total_documents": total_docs,
        "vocabulary_size": vocab_size,
        "tf_method": "relative_frequency",
        "idf_formula": "ln(N / DF)",
        "documents": doc_vectors,
    }

    with open(vectors_file, "w", encoding="utf-8") as file:
        json.dump(payload, file, ensure_ascii=False)


# ==========================================
# اجرای کامل فرآیند نمایه‌سازی
# ==========================================

def build_index() -> None:
    print("در حال خواندن و پیش‌پردازش اسناد...")
    documents = load_documents(DOCUMENTS_DIR)
    total_docs = len(documents)
    print(f"تعداد اسناد خوانده‌شده: {total_docs}")

    print("در حال ساخت Vocabulary و محاسبه DF...")
    vocabulary, df_counts = build_vocabulary_and_df(documents)
    vocab_size = len(vocabulary)
    print(f"تعداد کل کلمات یکتا (Vocabulary): {vocab_size}")

    print("در حال محاسبه IDF...")
    idf_map = compute_idf(vocabulary, df_counts, total_docs)

    print("در حال ساخت بردارهای TF-IDF برای هر سند...")
    doc_vectors = []
    for doc in documents:
        vector = compute_tfidf_vector(doc["tokens"], vocabulary, idf_map)
        doc_vectors.append({
            "filename": doc["filename"],
            "product_id": doc["product_id"],
            "title": doc["title"],
            "vector": vector,
        })

    save_words_file(vocabulary, df_counts, WORDS_FILE)
    save_vectors_file(total_docs, vocab_size, doc_vectors, VECTORS_FILE)

    print("\n========== نمایه‌سازی با موفقیت انجام شد ==========")
    print(f"فایل واژگان (words.txt): {WORDS_FILE}")
    print(f"فایل بردارها (vectors.json): {VECTORS_FILE}")

    # نمایش نمونه ۱۰ کلمه با بیشترین DF برای بررسی سلامت داده‌ها
    top_df_words = sorted(df_counts.items(), key=lambda item: item[1], reverse=True)[:10]
    print("\n۱۰ کلمه با بیشترین DF:")
    for word, df in top_df_words:
        print(f"  - {word}: DF={df}, IDF={idf_map[word]:.4f}")


if __name__ == "__main__":
    build_index()