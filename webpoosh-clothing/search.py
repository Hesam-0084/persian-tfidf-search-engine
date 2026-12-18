import json
import math
import sys
from collections import Counter
from pathlib import Path

import numpy as np

from preprocess import tokenize

sys.stdout.reconfigure(encoding="utf-8")

INDEX_DIR = Path("index")
WORDS_FILE = INDEX_DIR / "words.txt"
VECTORS_FILE = INDEX_DIR / "vectors.json"


class SearchEngine:
    """موتور جست‌وجوی مبتنی بر TF-IDF و شباهت کسینوسی (Cosine Similarity)."""

    def __init__(self, words_file: Path = WORDS_FILE, vectors_file: Path = VECTORS_FILE) -> None:
        self.words_file = words_file
        self.vectors_file = vectors_file
        self.vocab: list[str] = []
        self.word_to_idx: dict[str, int] = {}
        self.df: dict[str, int] = {}
        self.idf: np.ndarray = np.array([], dtype=np.float64)
        self.num_documents: int = 0
        self.documents: list[dict] = []
        self.doc_matrix: np.ndarray = np.array([], dtype=np.float64)
        self.doc_norms: np.ndarray = np.array([], dtype=np.float64)
        self.load_index()

    def load_index(self) -> None:
        """بارگذاری فایل‌های index/words.txt و index/vectors.json."""
        if not self.words_file.exists() or not self.vectors_file.exists():
            raise FileNotFoundError(
                "فایل‌های نمایه پیدا نشدند. ابتدا indexer.py را اجرا کنید."
            )

        # ۱. خواندن واژگان و DF با حفظ ترتیب دقیق words.txt
        self.vocab = []
        self.df = {}
        for line in self.words_file.read_text(encoding="utf-8").splitlines():
            parts = line.strip().rsplit(" ", 1)
            if len(parts) == 2:
                word, df_val = parts[0], int(parts[1])
                self.vocab.append(word)
                self.df[word] = df_val

        self.word_to_idx = {w: i for i, w in enumerate(self.vocab)}

        # ۲. خواندن بردارهای اسناد از vectors.json
        data = json.loads(self.vectors_file.read_text(encoding="utf-8"))
        self.num_documents = int(data["num_documents"])
        self.documents = data["documents"]

        # ۳. محاسبه IDF با لگاریتم طبیعی
        self.idf = np.array(
            [math.log(self.num_documents / self.df[w]) for w in self.vocab],
            dtype=np.float64,
        )

        # ۴. تبدیل بردار اسناد به ماتریس NumPy و پیش‌محاسبه نرم (طول) هر بردار
        self.doc_matrix = np.array(
            [doc["vector"] for doc in self.documents],
            dtype=np.float64,
        )
        self.doc_norms = np.linalg.norm(self.doc_matrix, axis=1)

    def build_query_vector(self, query: str) -> np.ndarray:
        """تبدیل کوئری کاربر به بردار TF-IDF هم‌طول با Vocabulary."""
        tokens = tokenize(query)
        q_vec = np.zeros(len(self.vocab), dtype=np.float64)
        if not tokens:
            return q_vec

        counts = Counter(tokens)
        total_words = len(tokens)
        for word, count in counts.items():
            idx = self.word_to_idx.get(word)
            if idx is not None:
                tf = count / total_words
                q_vec[idx] = tf * self.idf[idx]
        return q_vec

    @staticmethod
    def dot_product(vec_a: np.ndarray, vec_b: np.ndarray) -> float:
        """محاسبه حاصل‌ضرب داخلی (Dot Product) دو بردار."""
        return float(np.dot(vec_a, vec_b))

    def search(self, query: str, top_k: int = 5, method: str = "cosine") -> list[dict]:
        """جست‌وجوی کوئری و بازگرداندن حداکثر top_k سند برتر با امتیاز غیرصفر."""
        q_vec = self.build_query_vector(query)
        q_norm = float(np.linalg.norm(q_vec))
        if q_norm == 0.0:
            return []

        # حاصل‌ضرب داخلی بردار کوئری با تمام اسناد
        dots = self.doc_matrix @ q_vec

        if method == "dot":
            scores = dots
        else:
            # Cosine Similarity: (A . B) / (||A|| * ||B||)
            denom = self.doc_norms * q_norm
            scores = np.where(denom > 0, dots / denom, 0.0)

        # مرتب‌سازی نزولی و حذف اسناد با امتیاز صفر
        ranked_indices = np.argsort(scores)[::-1]
        results = []
        for idx in ranked_indices:
            score = float(scores[idx])
            if score <= 0.0:
                break
            doc = self.documents[idx]
            results.append({
                "doc_id": doc["doc_id"],
                "title": doc["title"],
                "score": round(score, 4),
            })
            if len(results) >= top_k:
                break
        return results


def format_results(query: str, results: list[dict]) -> str:
    """قالب‌بندی استاندارد خروجی جست‌وجو مطابق شرح تمرین."""
    lines = [f"Search Query: {query}", "Top 5 Results:"]
    if not results:
        lines.append("  نتیجه مرتبطی یافت نشد.")
    else:
        for i, item in enumerate(results, 1):
            lines.append(f"{i}. {item['title']} ({item['doc_id']})")
            lines.append(f"   Score: {item['score']:.4f}")
    return "\n".join(lines)


if __name__ == "__main__":
    engine = SearchEngine()
    test_queries = [
        "شلوار جین کارگو",
        "شلوار جین بوت کات طوسی",
    ]
    for q in test_queries:
        res = engine.search(q, top_k=5, method="cosine")
        print(format_results(q, res))
        print("-" * 50)
