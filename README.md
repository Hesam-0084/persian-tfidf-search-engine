<div align="right">

**English** | [فارسی](./README.fa.md)

</div>

# Persian TF-IDF Search Engine & Web Crawler (From Scratch)

Two complete **Information Retrieval (IR)** systems implemented from scratch in Python (without `scikit-learn`), combining polite web crawling via **Crawlee** (`robots.txt` compliant) with custom Persian text normalization, TF-IDF vector indexing, and Cosine Similarity search across real Persian e-commerce product datasets.

## Included Sub-Projects

| Directory | Data Source | Documents | Vocabulary | Highlights |
|---|---|---|---|---|
| `kalatik-mobiles/` | Kalatik Mobile Store | 124 products | 2,035 unique terms | Sitemap discovery, Crawlee scraper, custom Persian tokenizer, TF-IDF + Cosine Similarity |
| `webpoosh-clothing/` | Webpoosh Clothing Store | 130 products | 557 unique terms | JSON-LD + HTML extraction, `robots.txt` + rate-limited Crawlee crawler, TF-IDF + Cosine Similarity & Dot Product |

## Key Technical Features

- **Polite Crawling:** Built with `crawlee` (`BeautifulSoupCrawler` + `HttpxHttpClient`) with concurrency and rate limits and `robots.txt` compliance.
- **Persian Text Normalization (`preprocess.py`):** Unifies Arabic/Persian characters (`ي/ى/ئ → ی`, `ك → ک`, `ة/ۀ → ه`), normalizes Persian/Arabic digits, strips diacritics & kashida, normalizes ZWNJ, removes punctuation/URLs, and filters Persian stopwords.
- **Manual TF-IDF & Cosine Similarity (`indexer.py`, `search.py`):**
  - Relative Term Frequency: `TF(t, d) = Count(t, d) / TotalWords(d)`
  - Inverse Document Frequency: `IDF(t) = ln(N / DF(t))`
  - Vector Ranking: `Cosine(Q, D) = (Q · D) / (||Q|| × ||D||)`

## Getting Started

Requires **Python 3.12+**:

```bash
pip install "crawlee[httpx]" requests beautifulsoup4 numpy
```

### Run Kalatik Mobile Search Engine
```bash
cd kalatik-mobiles
python indexer.py
python main.py
```

### Run Webpoosh Clothing Search Engine
```bash
cd webpoosh-clothing
python indexer.py
python main.py
```
