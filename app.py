from pathlib import Path
import streamlit as st
from config import DOCS_DIR
from ingest import get_collection, index_file
from rag import answer, list_sources, overview, retrieve
from studio import TOOLS, show

st.set_page_config(page_title="Mon NotebookLM local", page_icon="📚", layout="wide")
st.title("📚 Mon NotebookLM local")
history = st.session_state.setdefault("history", [])
Path(DOCS_DIR).mkdir(exist_ok=True)

with st.sidebar:
    st.header("Sources")
    uploads = st.file_uploader("Importer des documents", type=["pdf", "docx", "txt", "md"],
                               accept_multiple_files=True)
    if st.button("Indexer", disabled=not uploads):
        col = get_collection()
        for f in uploads:
            path = Path(DOCS_DIR) / Path(f.name).name
            path.write_bytes(f.getvalue())
            with st.spinner(f"Indexation de {f.name}..."):
                try:
                    st.write(f"{f.name} : {index_file(col, path)}")
                except Exception as e:
                    st.error(f"{f.name} : {e}")
    selected = [s for s in list_sources() if st.checkbox(s, value=True, key=f"src-{s}")]
    summarize = st.button("📝 Résumer les sources", disabled=not selected)

mode = st.radio("Mode", ["💬 Chat", *TOOLS], horizontal=True, label_visibility="collapsed")
if mode != "💬 Chat" and not summarize:
    show(mode, selected)
    st.stop()

for m in history:
    st.chat_message(m["role"]).markdown(m["content"])

question = st.chat_input("Posez votre question...")
if summarize:
    question = "Résume les points principaux de chaque document."

if question:
    st.chat_message("user").markdown(question)
    passages = overview(selected, max(1, 12 // len(selected))) if summarize else retrieve(question, selected)
    with st.chat_message("assistant"):
        reply = st.write_stream(answer(question, passages, history))
        with st.expander("Extraits utilisés"):
            for i, p in enumerate(passages, 1):
                st.markdown(f"**[{i}] {p['source']}**, p.{p['page']}")
                st.text(p["text"])
    history += [{"role": "user", "content": question}, {"role": "assistant", "content": reply}]