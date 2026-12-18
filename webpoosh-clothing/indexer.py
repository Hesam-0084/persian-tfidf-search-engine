import json
import math
import sys
from collections import Counter
from pathlib import Path

from preprocess import tokenize

sys.stdout.reconfigure(encoding="utf-8")

DOCUMENTS_DIR = Path("documents")
INDEX_DIR = Path("index")
WORDS_FILE = INDEX_DIR / "words.txt"
VECTORS_FILE = INDEX_DIR / "vectors.json"


def extract_title(raw_text: str, fallback: str) -> str:
    """استخراج عنوان محصول از خط Title: در فایل متنی."""
    for line in raw_text.splitlines():
        if line.startswith("Title:"):
            title = line.split("Title:", 1)[1].strip()
            if title:
                return title
    return fallback


def build_index() -> dict:
    """ساخت کامل Vocabulary، محاسبه DF/IDF و تولید بردارهای TF-IDF برای همه اسناد."""
    INDEX_DIR.mkdir(parents=True, exist_ok=True)

    doc_paths = sorted(DOCUMENTS_DIR.glob("*.txt"))
    if not doc_paths:
        raise FileNotFoundError(f"هیچ فایل متنی (.txt) در پوشه {DOCUMENTS_DIR} پیدا نشد!")

    num_docs = len(doc_paths)
    docs_data = []
    df_counter: Counter[str] = Counter()

    # ۱. خواندن اسناد، پیش‌پردازش و شمارش DF
    for path in doc_paths:
        raw_text = path.read_text(encoding="utf-8")
        title = extract_title(raw_text, path.stem)
        tokens = tokenize(raw_text)
        term_counts = Counter(tokens)

        # DF یعنی تعداد اسنادی که کلمه حداقل یک بار در آن‌ها آمده است
        for unique_term in term_counts.keys():
            df_counter[unique_term] += 1

        docs_data.append({
            "doc_id": path.name,
            "title": title,
            "total_words": len(tokens),
            "term_counts": term_counts,
        })

    # ۲. تشکیل Vocabulary با ترتیب الفبایی ثابت در کل سیستم
    vocab = sorted(df_counter.keys())
    vocab_size = len(vocab)

    # ۳. ذخیره واژگان و DF در index/words.txt
    with WORDS_FILE.open("w", encoding="utf-8") as wf:
        for word in vocab:
            wf.write(f"{word} {df_counter[word]}\n")

    # ۴. محاسبه IDF با لگاریتم طبیعی: IDF(t) = ln(N / DF(t))
    idf_values = [math.log(num_docs / df_counter[word]) for word in vocab]

    # ۵. محاسبه بردار TF-IDF برای هر سند (TF نسبی: Count / TotalWords)
    indexed_documents = []
    for doc in docs_data:
        total_words = doc["total_words"]
        term_counts = doc["term_counts"]

        if total_words == 0:
            vector = [0.0] * vocab_size
        else:
            vector = [
                round((term_counts[word] / total_words) * idf_values[i], 6)
                if word in term_counts
                else 0.0
                for i, word in enumerate(vocab)
            ]

        indexed_documents.append({
            "doc_id": doc["doc_id"],
            "title": doc["title"],
            "vector": vector,
        })

    # ۶. ذخیره بردارها در index/vectors.json
    payload = {
        "num_documents": num_docs,
        "vocab_size": vocab_size,
        "documents": indexed_documents,
    }
    VECTORS_FILE.write_text(
        json.dumps(payload, ensure_ascii=False),
        encoding="utf-8",
    )

    return {
        "num_documents": num_docs,
        "vocab_size": vocab_size,
        "words_file": str(WORDS_FILE),
        "vectors_file": str(VECTORS_FILE),
        "sample_words": [(w, df_counter[w], round(idf_values[i], 4)) for i, w in enumerate(vocab[:10])],
    }


if __name__ == "__main__":
    stats = build_index()
    print("=" * 60)
    print("ساخت نمایه (TF-IDF Index) با موفقیت انجام شد!")
    print("=" * 60)
    print(f"تعداد کل اسناد (N): {stats['num_documents']}")
    print(f"اندازه واژگان (Vocabulary Size): {stats['vocab_size']}")
    print(f"فایل واژگان و DF: {stats['words_file']}")
    print(f"فایل بردارها: {stats['vectors_file']}")
    print("\nنمونه ۱۰ کلمه اول واژگان (کلمه | DF | IDF):")
    for word, df, idf in stats["sample_words"]:
        print(f"  - {word} | DF={df} | IDF={idf}")
