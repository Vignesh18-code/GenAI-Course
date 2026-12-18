import os
import re
import tempfile

import streamlit as st
from dotenv import load_dotenv
from langchain_community.document_loaders import PyPDFLoader
from langchain_community.vectorstores import FAISS
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

load_dotenv()  # puts OPENAI_API_KEY from .env into the environment

st.set_page_config(page_title="Multi-PDF RAG", page_icon="📚", layout="wide")

st.markdown("""
<style>
.block-container {padding-top: 2rem; max-width: 1100px;}
.hero {background: linear-gradient(135deg, #6d28d9 0%, #4f46e5 60%, #0ea5e9 100%);
       color: #fff; padding: 1.6rem 1.8rem; border-radius: 18px; margin-bottom: 1.2rem;}
.hero h1 {color: #fff; font-size: 1.9rem; margin: 0 0 .3rem 0; padding: 0;}
.hero p {margin: 0; opacity: .9; font-size: 1rem;}
.step {border: 1px solid rgba(124,58,237,.25); border-radius: 14px; padding: 1rem 1.1rem; height: 100%;}
.step b {color: #7c3aed;}
.pill {display: inline-block; padding: .22rem .7rem; margin: .15rem .3rem .15rem 0;
       border-radius: 999px; font-size: .82rem; font-weight: 500;
       background: rgba(124,58,237,.12); color: #7c3aed; border: 1px solid rgba(124,58,237,.3);}
.pill.none {background: rgba(148,163,184,.15); color: #64748b; border-color: rgba(148,163,184,.4);}
.src-label {font-size: .8rem; opacity: .7; margin: .6rem 0 .2rem 0;}
[data-testid="stMetric"] {border: 1px solid rgba(124,58,237,.25); border-radius: 14px; padding: .7rem 1rem;}
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="hero">
  <h1>📚 Multi-PDF RAG with sources</h1>
  <p>Upload several PDFs, ask anything, and every answer shows the file and page it came from.</p>
</div>
""", unsafe_allow_html=True)

if not os.getenv("OPENAI_API_KEY"):
    st.error("OPENAI_API_KEY is not set. Add it to your .env file.")
    st.stop()


# ---------- Phase 1: index every uploaded PDF into ONE store ----------
def build_store(files, chunk_size):
    splitter = RecursiveCharacterTextSplitter(chunk_size=chunk_size, chunk_overlap=chunk_size * 15 // 100)
    chunks, pages_total = [], 0
    for f in files:
        # PyPDFLoader needs a real file path, so save the upload first
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
            tmp.write(f.getvalue())
            path = tmp.name
        pages = PyPDFLoader(path).load()  # 1 document per page
        os.remove(path)

        for page in pages:
            page.metadata["source"] = f.name  # real file name, not the temp path
        pages_total += len(pages)
        chunks.extend(splitter.split_documents(pages))  # metadata is copied to every chunk

    if not chunks:
        return None, 0, pages_total
    store = FAISS.from_documents(chunks, OpenAIEmbeddings())
    return store, len(chunks), pages_total


# ---------- Sidebar: upload and settings ----------
with st.sidebar:
    st.header("📂 Your documents")
    files = st.file_uploader("Upload PDFs", type="pdf", accept_multiple_files=True)
    st.divider()
    st.header("⚙️ Settings")
    chunk_size = st.select_slider("Chunk size (characters)", options=[500, 750, 1000, 1500, 2000], value=1000,
                                  help="Changing this rebuilds the index. Overlap is 15% of the chunk size.")
    k = st.slider("Chunks to retrieve (k)", 2, 8, 4)
    if st.button("🧹 Clear chat", width="stretch"):
        st.session_state.messages = []

if not files:
    st.session_state.pop("store", None)
    c1, c2, c3 = st.columns(3)
    c1.markdown('<div class="step"><b>1. Upload</b><br>Add several PDFs at once in the sidebar.</div>',
                unsafe_allow_html=True)
    c2.markdown('<div class="step"><b>2. Index</b><br>They are chunked, embedded and stored in one FAISS database.</div>',
                unsafe_allow_html=True)
    c3.markdown('<div class="step"><b>3. Ask</b><br>Get answers with the file and page of every source.</div>',
                unsafe_allow_html=True)
    st.stop()

index_key = (tuple(sorted(f.name for f in files)), chunk_size)
if st.session_state.get("index_key") != index_key:  # rebuild only when files or chunk size change
    with st.spinner(f"Reading, chunking and embedding {len(files)} PDF(s)..."):
        store, count, pages_total = build_store(files, chunk_size)
    if store is None:
        st.error("No text found in these PDFs (scanned images can't be read).")
        st.stop()
    st.session_state.store = store
    st.session_state.chunk_count = count
    st.session_state.page_count = pages_total
    st.session_state.index_key = index_key
    st.session_state.messages = []
    st.toast(f"Indexed {count} chunks", icon="✅")

names = index_key[0]
m1, m2, m3, m4 = st.columns(4)
m1.metric("Files", len(names))
m2.metric("Pages", st.session_state.page_count)
m3.metric("Chunks indexed", st.session_state.chunk_count)
m4.metric("Chunk size", f"{chunk_size} chars")
st.success(f"Indexed {st.session_state.chunk_count} chunks from: {', '.join(names)}")


# ---------- Phase 2: answer with sources ----------
PROMPT = """Answer the question using only the context below.
Each block starts with its source as [file - page].
After each fact, cite the source it came from in the same [file - page] form.
If the sources disagree, say so clearly and give each source's answer with its citation.
If the answer is not in the context, reply exactly: "I don't know from these documents."

Context:
{context}

Question: {question}"""


def label(doc):
    return f"{doc.metadata['source']} - page {doc.metadata['page'] + 1}"  # page starts at 0


def cited_sources(answer, docs):
    """Sources the answer actually cites; all retrieved ones if it cites none."""
    if "don't know from these documents" in answer.lower():
        return []
    retrieved = list(dict.fromkeys(label(d) for d in docs))  # remove duplicates, keep order
    cited = [s for s in retrieved if s in answer]
    return cited or retrieved


def show_sources(sources, chunks):
    st.markdown('<div class="src-label">SOURCES</div>', unsafe_allow_html=True)
    if sources:
        st.markdown("".join(f'<span class="pill">📄 {s}</span>' for s in sources), unsafe_allow_html=True)
    else:
        st.markdown('<span class="pill none">No source: not found in your documents</span>', unsafe_allow_html=True)
    with st.expander(f"🔎 See the {len(chunks)} retrieved chunks"):
        for c in chunks:
            st.markdown(f"**{c['label']}**")
            st.caption(c["text"][:500] + ("..." if len(c["text"]) > 500 else ""))


if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:  # replay the chat on every rerun
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg["role"] == "assistant":
            show_sources(msg["sources"], msg["chunks"])

question = st.chat_input("Ask a question about your PDFs...")

if question:
    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        with st.spinner("Searching your PDFs..."):
            retriever = st.session_state.store.as_retriever(search_kwargs={"k": k})
            docs = retriever.invoke(question)  # searches across ALL uploaded PDFs
            context = "\n\n".join(f"[{label(d)}]\n{d.page_content}" for d in docs)
            llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
            answer = llm.invoke(PROMPT.format(context=context, question=question)).content

        sources = cited_sources(answer, docs)
        chunks = [{"label": label(d), "text": d.page_content} for d in docs]
        st.markdown(answer)
        show_sources(sources, chunks)

    st.session_state.messages.append({"role": "user", "content": question})
    st.session_state.messages.append({"role": "assistant", "content": answer,
                                      "sources": sources, "chunks": chunks})
