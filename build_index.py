"""Command line: turn your PDFs / text files into a search index.

    python build_index.py              # index data/texts/*.txt
    python build_index.py --extract    # first convert data/pdfs/*.pdf -> data/texts
"""
import argparse

from indexer import Index, read_texts
from config import INDEX_PATH, PDF_DIR, TEXT_DIR


def main():
    ap = argparse.ArgumentParser(description="Build the LHC search index")
    ap.add_argument("--extract", action="store_true", help="extract text from PDFs first")
    args = ap.parse_args()

    if args.extract:
        from extract import extract_all
        n = extract_all()
        print(f"Extracted {n} PDF(s) from {PDF_DIR} into {TEXT_DIR}")

    docs = read_texts()
    if not docs:
        raise SystemExit(f"No .txt files in {TEXT_DIR}. Add PDFs to {PDF_DIR} and run with --extract.")

    ix = Index().build(docs)
    ix.save()
    print(f"Indexed {ix.N} documents, {len(ix.postings)} unique terms -> {INDEX_PATH}")


if __name__ == "__main__":
    main()
