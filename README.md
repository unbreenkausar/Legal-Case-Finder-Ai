<div align="center">

<img src="assets/banner.svg" alt="Case Finder: search Lahore High Court judgments" width="100%">

<br>

![Python](https://img.shields.io/badge/Python-3.9%2B-0F5C4D?style=flat-square&logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/UI-Streamlit-0F5C4D?style=flat-square&logo=streamlit&logoColor=white)
![Ranking](https://img.shields.io/badge/Ranking-BM25%20%2B%20TF--IDF-14302A?style=flat-square)
![Search modes](https://img.shields.io/badge/Search%20modes-6-14302A?style=flat-square)
![OCR](https://img.shields.io/badge/Scanned%20PDFs-OCR%20ready-FFE08A?style=flat-square&labelColor=14302A)

**Find the right judgment in seconds: by words, exact phrases, wildcards or Boolean logic.**

</div>

<img src="assets/divider.svg" width="100%" alt="">

## See it work

<div align="center">
<img src="assets/demo.svg" alt="Animated demo: Boolean, phrase and wildcard searches over sample judgments" width="100%">
</div>

> The demo uses the 8 **fictional sample judgments** in `data/texts`. Scores are illustrative and may differ slightly on your machine.

## Why this exists

Court judgments are long, scanned and hard to search. Case Finder turns a folder of Lahore High Court PDFs into a searchable library:

- reads PDFs directly, and falls back to **OCR** when a PDF is a scan
- cleans every document the same way it cleans your query, so words always match
- answers **six kinds of search** from one positional index
- shows **highlighted snippets** and a relevance bar on every result

<img src="assets/divider.svg" width="100%" alt="">

## Quick start

```bash
git clone <your-repo-url> lhc_search      # or unzip lhc_search.zip
cd lhc_search
pip install -r requirements.txt
streamlit run app.py
```

The app opens at `http://localhost:8501` and works straight away with the sample judgments.

<details>
<summary><b>Use your own PDFs</b></summary>

1. Copy your PDFs into `data/pdfs/`
2. Delete the `SAMPLE` files in `data/texts/` if you do not want them in the index
3. Build the index:
   ```bash
   python build_index.py --extract
   ```
4. Restart the app: `streamlit run app.py`

Already have `.txt` files? Put them in `data/texts/` and run `python build_index.py` (no `--extract`).

> **Changed your documents?** The app loads the saved index `data/index.pkl`. Run `python build_index.py` again (or delete that file) so new documents are picked up.
</details>

<details>
<summary><b>Scanned PDFs: install OCR tools</b></summary>

| System | Command |
|---|---|
| Ubuntu / Debian / Colab | `apt-get install -y poppler-utils tesseract-ocr` |
| macOS | `brew install poppler tesseract` |
| Windows | Install [Poppler](https://github.com/oschwartzman/poppler-windows) and [Tesseract](https://github.com/UB-Mannheim/tesseract/wiki), then add both to `PATH` |

For Urdu text, install the Urdu language pack (`tesseract-ocr-urd`) and set `OCR_LANG = "eng+urd"` in `config.py`.
</details>

<img src="assets/divider.svg" width="100%" alt="">

## Search guide

In **Auto** mode the app reads your query and picks the right search for you.

| You type | Mode | What you get |
|---|---|---|
| `minor rights violation` | BM25 ranking | Documents ranked by how well they match all the words |
| `crime AND theft` | Boolean | Documents containing both words |
| `theft OR robbery` | Boolean | Documents containing either word |
| `violence AND NOT minor` | Boolean | Violence cases that do not mention a minor |
| `(theft OR robbery) AND NOT minor` | Boolean | Brackets work, so you control the logic |
| `viol*` | Wildcard | violence, violation, violated and so on |
| `"court gave judgment"` | Phrase | Those words next to each other, in that order |

```mermaid
flowchart LR
    Q([Your query]) --> D{Auto-detect}
    D -- "in quotes" --> P[Phrase search]
    D -- "AND / OR / NOT / brackets" --> B[Boolean search]
    D -- "contains *" --> W[Wildcard search]
    D -- "plain words" --> R[BM25 ranking]
    P --> S[Rank and highlight]
    B --> S
    W --> S
    R --> S
    S --> UI([Result cards])
```

<details>
<summary><b>How Boolean queries are evaluated</b></summary>

`NOT` binds tighter than `AND`, and `AND` tighter than `OR`. Two words next to each other are treated as `AND`.

`(theft OR robbery) AND NOT minor` becomes, in reverse Polish form:

```
theft  robbery  OR  minor  NOT  AND
```

Each word is looked up in the index to get a set of documents, then `OR` is a union, `AND` an intersection and `NOT` takes everything except that set. Matching documents are then ordered by BM25 so the best ones come first.
</details>

<img src="assets/divider.svg" width="100%" alt="">

## How it works

<div align="center">
<img src="assets/pipeline.svg" alt="Pipeline: PDF files, extract, clean, index, search, app" width="100%">
</div>

1. **Extract** reads the PDF text layer and runs OCR only when a PDF has almost no text.
2. **Clean** lowercases, keeps letters only, removes stopwords and stems words (`violation` and `violated` share a stem).
3. **Index** stores, for every stem, the documents and word positions where it appears. Positions make phrase search possible.
4. **Search** looks the query up in the index and scores matches.
5. **App** shows results with snippets, highlights and a relevance bar.

<details>
<summary><b>Ranking formulas</b></summary>

```
BM25    score(d) = sum over query terms t of
                   idf(t) * tf * (k1 + 1) / (tf + k1 * (1 - b + b * |d| / avgdl))
                   idf(t) = ln(1 + (N - df + 0.5) / (df + 0.5)),   k1 = 1.5,  b = 0.75

TF-IDF  score(d) = cosine( tf*idf of the query , tf*idf of document d )
                   idf(t) = ln((1 + N) / (1 + df)) + 1
```

`tf` is how often the term appears in the document, `df` is how many documents contain it, `N` is the number of documents, `|d|` is the document length and `avgdl` the average length. The **Compare rankers** tab in the app shows where the two methods disagree.
</details>

## Project structure

```
lhc_search/
├── app.py            Streamlit interface (Search, Compare rankers, Library, How it works)
├── search.py         Boolean, wildcard, phrase, BM25 and TF-IDF
├── indexer.py        positional inverted index, TF-IDF norms, save and load
├── preprocess.py     lowercase, tokenize, stopwords, stemming
├── extract.py        PDF to text, with OCR fallback
├── highlight.py      snippets and keyword highlighting
├── build_index.py    command line index builder
├── config.py         paths, BM25 settings, stopwords
├── requirements.txt
├── .streamlit/       app theme
├── assets/           animated SVGs used in this README
└── data/
    ├── pdfs/         your PDFs go here
    ├── texts/        extracted text (8 fictional samples included)
    └── index.pkl     saved index (created on first run)
```

## Troubleshooting

| Problem | Fix |
|---|---|
| `ModuleNotFoundError: nltk` | `pip install -r requirements.txt` |
| New documents do not show up | Run `python build_index.py`, or delete `data/index.pkl` |
| App says "No documents indexed yet" | Add `.txt` files to `data/texts` or PDFs to `data/pdfs` and run `python build_index.py --extract` |
| OCR fails with `TesseractNotFoundError` or a Poppler error | Install the OCR tools listed above |
| A Boolean query returns nothing | Check spelling and brackets. Words like `the` and `of` are ignored |

## Roadmap

- [x] PDF extraction with OCR fallback
- [x] Boolean search with brackets and correct precedence
- [x] Wildcard, phrase, BM25 and TF-IDF search
- [x] Highlighted snippets and a relevance bar
- [ ] Evaluation: precision, recall and nDCG on a set of test queries
- [ ] Urdu OCR and Urdu query support
- [ ] Semantic search with embeddings, combined with BM25
- [ ] Filters by date, judge and case type
- [ ] REST API for other apps

<img src="assets/divider.svg" width="100%" alt="">

<div align="center">
<sub>Built from the MSAIF24M024 information retrieval notebook. Sample judgments are fictional and for demonstration only.</sub>
</div>
