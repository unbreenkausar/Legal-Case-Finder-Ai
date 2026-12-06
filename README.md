# Case Finder: LHC document search

Small search app built from the MSAIF24M024 notebook.

## Files
| File | Job |
|---|---|
| `config.py` | paths, BM25 settings, stopwords |
| `extract.py` | PDF to text (OCR fallback for scans) |
| `preprocess.py` | lowercase, tokenize, stopwords, stemming |
| `indexer.py` | positional inverted index, TF-IDF norms, save/load |
| `search.py` | Boolean (with parentheses), wildcard, phrase, BM25, TF-IDF |
| `highlight.py` | snippets and keyword highlighting |
| `build_index.py` | command line: build the index |
| `app.py` | Streamlit interface |

## Run
```bash
pip install -r requirements.txt
streamlit run app.py          # works at once with the 8 fictional sample judgments in data/texts
```

## Use your own PDFs
```bash
# copy PDFs into data/pdfs  (scanned PDFs need poppler + tesseract installed)
python build_index.py --extract
streamlit run app.py
```
Delete the `SAMPLE` files in `data/texts` first if you do not want them in the index.
