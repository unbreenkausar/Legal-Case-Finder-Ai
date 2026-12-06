"""Case Finder: a small Streamlit app for searching Lahore High Court documents.

Run:  streamlit run app.py
"""
import html

import streamlit as st

from highlight import mark, snippet
from indexer import load_or_build
from search import SearchEngine

st.set_page_config(page_title="Case Finder", page_icon="⚖️", layout="wide")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600&family=Source+Serif+4:opsz,wght@8..60,500;8..60,700&display=swap');
html, body, [class*="css"], .stApp { font-family: 'IBM Plex Sans', sans-serif; }
h1, h2, h3, .case h4, .masthead h1 { font-family: 'Source Serif 4', Georgia, serif !important; letter-spacing: -0.01em; }
.masthead { padding: 0.4rem 0 1.2rem 0; max-width: 46rem; }
.masthead h1 { font-size: 2.6rem; margin: 0; color: #14302A; }
.masthead p { color: #5B6B6F; font-size: 1.05rem; margin: .3rem 0 0 0; }

/* each result is a case-file card: spine on the left, fill = relevance */
.case { position: relative; background: #fff; border: 1px solid #D5DCD8; border-radius: 4px 10px 10px 4px;
        padding: 1rem 1.2rem 1rem 1.5rem; margin: 0 0 .9rem 0; overflow: hidden; }
.case .spine { position: absolute; left: 0; top: 0; bottom: 0; width: 7px; background: #DCE5E0; }
.case .spine i { position: absolute; left: 0; right: 0; bottom: 0; background: #0F5C4D; }
.case h4 { margin: 0 0 .25rem 0; font-size: 1.15rem; color: #14302A; }
.case .meta { color: #5B6B6F; font-size: .82rem; margin-bottom: .5rem; }
.case .meta b { color: #0F5C4D; font-weight: 600; }
.case p { margin: 0; line-height: 1.55; font-size: .95rem; max-width: 70ch; }
mark { background: #FFE08A; color: inherit; padding: 0 2px; border-radius: 2px; }
.fulltext { white-space: pre-wrap; line-height: 1.65; font-size: .95rem; max-width: 75ch; }
.how { background:#E2E8E4; border-radius:8px; padding:.6rem .9rem; font-size:.9rem; margin-bottom:.8rem; }
</style>
""", unsafe_allow_html=True)


@st.cache_resource(show_spinner="Building index from data/texts …")
def get_engine() -> SearchEngine:
    return SearchEngine(load_or_build())


engine = get_engine()
ix = engine.ix

MODE_LABELS = {
    "auto": "Auto (detect from query)",
    "bm25": "Ranked: BM25",
    "tfidf": "Ranked: TF-IDF",
    "boolean": "Boolean (AND, OR, NOT)",
    "wildcard": "Wildcard (viol*)",
    "phrase": "Exact phrase",
}
EXAMPLES = ["theft OR robbery", "violence AND NOT minor", "viol*",
            '"court gave judgment"', "minor rights violation", "(theft OR robbery) AND NOT minor"]


def set_query(text: str):
    st.session_state["q"] = text


# ---------------- sidebar ----------------
with st.sidebar:
    st.subheader("Search settings")
    mode = st.radio("Mode", list(MODE_LABELS), format_func=MODE_LABELS.get)
    top_n = st.slider("Results to show", 3, 30, 8)
    st.divider()
    st.metric("Documents", ix.N)
    st.metric("Unique terms", f"{len(ix.postings):,}")
    st.metric("Average length (words)", f"{ix.avg_len:,.0f}")

st.markdown("""<div class="masthead"><h1>Case Finder</h1>
<p>Search Lahore High Court judgments by words, exact phrases, wildcards or logic.</p></div>""",
            unsafe_allow_html=True)

if ix.N == 0:
    st.error("No documents indexed yet. Add PDFs to data/pdfs and run "
             "`python build_index.py --extract`, or put .txt files in data/texts.")
    st.stop()

tab_search, tab_compare, tab_library, tab_help = st.tabs(
    ["Search", "Compare rankers", "Library", "How it works"])

# ---------------- search ----------------
with tab_search:
    st.text_input("Search", key="q", label_visibility="collapsed",
                  placeholder='Try: violence AND NOT minor   |   viol*   |   "court gave judgment"')
    cols = st.columns(len(EXAMPLES))
    for c, ex in zip(cols, EXAMPLES):
        c.button(ex, key=f"ex_{ex}", on_click=set_query, args=(ex,), use_container_width=True)

    query = st.session_state.get("q", "")
    res = engine.search(query, mode, top_n)

    if not query.strip():
        st.info("Type a query above or tap an example. Auto mode picks Boolean, wildcard, "
                "phrase or ranked search for you.")
    elif not res.hits:
        st.warning("No judgments matched. Use fewer words, add a wildcard like `viol*`, "
                   "or switch to a ranked mode.")
    else:
        st.markdown(f"<div class='how'>Searched as <b>{MODE_LABELS.get(res.mode, res.mode)}</b>. "
                    f"Showing {len(res.hits)} of {res.total} matching judgments."
                    f"{' ' + html.escape(res.note) if res.note else ''}</div>", unsafe_allow_html=True)
        top = max(score for _, score in res.hits) or 1.0
        for doc, score in res.hits:
            pct = int(round(100 * score / top)) if top else 0
            label = f"{int(score)} match{'es' if score != 1 else ''}" if res.mode == "phrase" else f"relevance {pct}%"
            st.markdown(f"""<div class="case"><div class="spine"><i style="height:{max(pct, 8)}%"></i></div>
<h4>{html.escape(ix.titles[doc])}</h4>
<div class="meta">{html.escape(doc)} &nbsp; <b>{label}</b></div>
<p>{snippet(ix.docs[doc], res.highlight)}</p></div>""", unsafe_allow_html=True)
            with st.expander("Read full text"):
                st.markdown(f"<div class='fulltext'>{mark(ix.docs[doc], res.highlight)}</div>",
                            unsafe_allow_html=True)

# ---------------- compare ----------------
with tab_compare:
    st.write("The same query ranked by BM25 and by TF-IDF. Arrows show how a document moves between the two.")
    cq = st.session_state.get("q", "").strip()
    if not cq:
        st.info("Enter a query in the Search tab first.")
    else:
        bm = engine.search(cq, "bm25", 5).hits
        tf = engine.search(cq, "tfidf", 5).hits
        tf_rank = {d: i for i, (d, _) in enumerate(tf)}
        bm_rank = {d: i for i, (d, _) in enumerate(bm)}
        left, right = st.columns(2)
        for col, name, hits, other in ((left, "BM25", bm, tf_rank), (right, "TF-IDF", tf, bm_rank)):
            col.subheader(name)
            for i, (d, s) in enumerate(hits):
                if d not in other:
                    move = "only here"
                else:
                    diff = other[d] - i
                    move = "same rank" if diff == 0 else (f"▲ {diff} higher" if diff > 0 else f"▼ {-diff} lower")
                col.markdown(f"**{i + 1}.** {ix.titles[d]}  \n<small>{d}, score {s:.3f}, {move} than in the other list</small>",
                             unsafe_allow_html=True)

# ---------------- library ----------------
with tab_library:
    rows = [{"Document": d, "Title": ix.titles[d], "Words": ix.doc_len[d],
             "Top keywords": ", ".join(ix.keywords.get(d, []))} for d in ix.docs]
    st.dataframe(rows, use_container_width=True, hide_index=True)
    pick = st.selectbox("Open a document", list(ix.docs), format_func=lambda d: ix.titles[d])
    st.markdown(f"<div class='fulltext'>{html.escape(ix.docs[pick])}</div>", unsafe_allow_html=True)

# ---------------- help ----------------
with tab_help:
    st.markdown("""
**Pipeline:** PDF → text (OCR if scanned) → lowercase, remove stopwords, stem → positional inverted index → search.

| You type | What happens |
|---|---|
| `theft robbery` | Ranked search (BM25) for documents about both words |
| `crime AND theft` | Boolean: documents containing both |
| `violence AND NOT minor` | Boolean: violence, but not minor |
| `(theft OR robbery) AND NOT minor` | Parentheses work; NOT binds tighter than AND, AND tighter than OR |
| `viol*` | Wildcard: violence, violation, violated … |
| `"court gave judgment"` | Exact phrase, words next to each other in order |

**Use your own data:** copy PDFs into `data/pdfs`, run `python build_index.py --extract`, then restart the app.
""")
