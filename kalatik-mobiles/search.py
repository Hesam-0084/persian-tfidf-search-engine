import json
import math
import sys
from collections import Counter
from pathlib import Path

import numpy as np

from preprocess import tokenize


# ==========================================
# مسیرهای پروژه
# ==========================================

BASE_DIR = Path(__file__).parent
INDEX_DIR = BASE_DIR / "index"
WORDS_FILE = INDEX_DIR / "words.txt"
VECTORS_FILE = INDEX_DIR / "vectors.json"


# ==========================================
# بارگذاری نمایه (Index)
# ==========================================

def load_vocabulary_and_df(words_file: Path = WORDS_FILE) -> tuple[list[str], dict[str, int]]:
    """خواندن واژگان و مقدار DF هر کلمه از words.txt با حفظ ترتیب دقیق."""
    if not words_file.exists():
        raise FileNotFoundError(f"فایل واژگان پیدا نشد: {words_file}")

    vocabulary: list[str] = []
    df_counts: dict[str, int] = {}

    with open(words_file, "r", encoding="utf-8") as file:
        for line in file:
            line = line.strip()
            if not line:
                continue
            parts = line.rsplit(" ", 1)
            if len(parts) != 2:
                continue
            word, df_str = parts
            vocabulary.append(word)
            df_counts[word] = int(df_str)

    return vocabulary, df_counts


def load_document_vectors(vectors_file: Path = VECTORS_FILE) -> tuple[int, list[dict]]:
    """خواندن بردارهای TF-IDF اسناد از vectors.json و تبدیل آن‌ها به آرایه NumPy."""
    if not vectors_file.exists():
        raise FileNotFoundError(f"فایل بردارها پیدا نشد: {vectors_file}")

    with open(vectors_file, "r", encoding="utf-8") as file:
        data = json.load(file)

    total_docs = data["total_documents"]
    documents = []

    for doc in data["documents"]:
        documents.append({
            "filename": doc["filename"],
            "product_id": doc["product_id"],
            "title": doc["title"],
            "vector": np.array(doc["vector"], dtype=np.float64),
        })

    return total_docs, documents


def load_index() -> dict:
    """بارگذاری یک‌باره کل نمایه برای استفاده در جست‌وجوهای متوالی."""
    vocabulary, df_counts = load_vocabulary_and_df()
    total_docs, documents = load_document_vectors()

    return {
        "vocabulary": vocabulary,
        "df_counts": df_counts,
        "total_docs": total_docs,
        "documents": documents,
    }


# ==========================================
# ساخت بردار Query و محاسبه شباهت
# ==========================================

def compute_query_vector(
    query: str,
    vocabulary: list[str],
    df_counts: dict[str, int],
    total_docs: int,
) -> tuple[np.ndarray, list[str], list[str]]:
    """تبدیل عبارت جست‌وجوی کاربر به بردار TF-IDF هم‌اندازه با Vocabulary."""
    tokens = tokenize(query)
    vocab_set = set(vocabulary)

    matched_tokens = [token for token in tokens if token in vocab_set]
    ignored_tokens = [token for token in tokens if token not in vocab_set]

    query_vector = np.zeros(len(vocabulary), dtype=np.float64)

    if not matched_tokens:
        return query_vector, matched_tokens, ignored_tokens

    term_counts = Counter(matched_tokens)
    total_matched = len(matched_tokens)

    for index, word in enumerate(vocabulary):
        count = term_counts.get(word, 0)
        if count > 0:
            tf = count / total_matched
            idf = math.log(total_docs / df_counts[word])
            query_vector[index] = tf * idf

    return query_vector, matched_tokens, ignored_tokens


def dot_product_similarity(vec_a: np.ndarray, vec_b: np.ndarray) -> float:
    """محاسبه شباهت با حاصل‌ضرب داخلی (Dot Product)."""
    return float(np.dot(vec_a, vec_b))


def cosine_similarity(vec_a: np.ndarray, vec_b: np.ndarray) -> float:
    """محاسبه شباهت کسینوسی (Cosine Similarity)."""
    norm_a = float(np.linalg.norm(vec_a))
    norm_b = float(np.linalg.norm(vec_b))

    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0

    return float(np.dot(vec_a, vec_b) / (norm_a * norm_b))


# ==========================================
# جست‌وجو و قالب‌بندی خروجی
# ==========================================

def search_documents(
    query: str,
    index_data: dict,
    top_k: int = 5,
    metric: str = "cosine",
) -> dict:
    """جست‌وجوی یک عبارت در مجموعه اسناد و برگرداندن top_k نتیجه برتر با امتیاز غیرصفر."""
    query_vector, matched_tokens, ignored_tokens = compute_query_vector(
        query=query,
        vocabulary=index_data["vocabulary"],
        df_counts=index_data["df_counts"],
        total_docs=index_data["total_docs"],
    )

    similarity_fn = cosine_similarity if metric == "cosine" else dot_product_similarity

    scored_results = []
    for doc in index_data["documents"]:
        score = similarity_fn(query_vector, doc["vector"])
        # طبق شرح تمرین، اسناد با امتیاز صفر در نتایج نمایش داده نمی‌شوند
        if score > 0.0:
            scored_results.append({
                "filename": doc["filename"],
                "product_id": doc["product_id"],
                "title": doc["title"],
                "score": score,
            })

    scored_results.sort(key=lambda item: item["score"], reverse=True)

    return {
        "query": query,
        "metric": metric,
        "matched_tokens": matched_tokens,
        "ignored_tokens": ignored_tokens,
        "results": scored_results[:top_k],
    }


def format_search_output(search_response: dict) -> str:
    """قالب‌بندی خوانای نتایج جست‌وجو برای نمایش در ترمینال و ذخیره در results.txt."""
    lines = [
        f"Search Query: {search_response['query']}",
        f"Similarity Metric: {search_response['metric'].capitalize()}",
        f"Top {len(search_response['results'])} Results:",
    ]

    if not search_response["results"]:
        lines.append("هیچ سند مرتبطی با امتیاز بیشتر از صفر پیدا نشد.")
    else:
        for rank, item in enumerate(search_response["results"], start=1):
            lines.append(f"{rank}. {item['title']}")
            lines.append(f"   Document: {item['filename']} (ID: {item['product_id']})")
            lines.append(f"   Score: {item['score']:.4f}")

    return "\n".join(lines)


if __name__ == "__main__":
    index_data = load_index()

    # اگر کوئری از طریق خط فرمان ارسال شده باشد، همان اجرا می‌شود
    if len(sys.argv) > 1:
        cli_query = " ".join(sys.argv[1:])
        response = search_documents(cli_query, index_data, top_k=5, metric="cosine")
        print(format_search_output(response))
    else:
        print("موتور جست‌وجو آماده است. برای خروج عبارت exit را وارد کنید.")
        while True:
            user_query = input("\nعبارت جست‌وجو را وارد کنید: ").strip()
            if not user_query or user_query.lower() == "exit":
                print("خروج از جست‌وجو.")
                break

            response = search_documents(user_query, index_data, top_k=5, metric="cosine")
            print("\n" + format_search_output(response))