"""Lecture -> nettoyage -> découpage -> embeddings -> ChromaDB."""
import hashlib, re, unicodedata
from pathlib import Path
import chromadb, docx, fitz, ollama
from config import *

def get_collection():
    client = chromadb.PersistentClient(path=DB_DIR)
    return client.get_or_create_collection(COLLECTION, metadata={"hnsw:space": "cosine"})

def read_pages(path):
    """Retourne une liste de (numéro de page, texte)."""
    ext = path.suffix.lower()
    if ext == ".pdf":
        with fitz.open(path) as pdf:
            return [(i + 1, p.get_text()) for i, p in enumerate(pdf)]
    if ext == ".docx":
        return [(1, "\n\n".join(p.text for p in docx.Document(path).paragraphs))]
    try:
        return [(1, path.read_text(encoding="utf-8-sig"))]
    except UnicodeDecodeError:   # ancien encodage arabe Windows
        return [(1, path.read_text(encoding="cp1256", errors="replace"))]

def clean(text):
    text = unicodedata.normalize("NFKC", text).replace("\u0640", "")  # tatweel
    text = re.sub(r"[ \t]+", " ", text)
    return re.sub(r"\n\s*\n+", "\n\n", text).strip()

def split(text):
    """Découpe en respectant paragraphes et phrases, avec chevauchement."""
    units = []
    for part in re.split(r"\n\n|(?<=[.!?؟؛])\s+", text):
        part = part.strip()
        while len(part) > CHUNK_SIZE:        # phrase géante : coupe sur un espace
            cut = part.rfind(" ", 0, CHUNK_SIZE)
            cut = cut if cut > 0 else CHUNK_SIZE
            units.append(part[:cut])
            part = part[cut:].strip()
        if part:
            units.append(part)
    chunks, cur = [], ""
    for u in units:
        if cur and len(cur) + len(u) + 1 > CHUNK_SIZE:
            chunks.append(cur)
            tail = cur[-CHUNK_OVERLAP:]
            cur = tail[tail.find(" ") + 1:]
        cur = f"{cur} {u}".strip()
    if cur:
        chunks.append(cur)
    return chunks

def index_file(col, path):
    name = path.relative_to(DOCS_DIR).as_posix()
    signature = f"{hashlib.sha256(path.read_bytes()).hexdigest()}-{CHUNK_SIZE}-{CHUNK_OVERLAP}-{EMBED_MODEL}"
    old = col.get(where={"source": name}, include=["metadatas"])
    if old["ids"] and all(m["sig"] == signature and m["total"] == len(old["ids"]) for m in old["metadatas"]):
        return "inchangé"
    rows = [(page, c) for page, t in read_pages(path) for c in split(clean(t))]
    if old["ids"]:
        col.delete(ids=old["ids"])
    if not rows:
        return "aucun texte (PDF scanné ? faire un OCR)"
    for start in range(0, len(rows), 16):
        batch = rows[start:start + 16]
        vectors = ollama.embed(model=EMBED_MODEL, input=[c for _, c in batch])["embeddings"]
        col.upsert(
            ids=[f"{name}#{start + i}" for i in range(len(batch))],
            embeddings=vectors,
            documents=[c for _, c in batch],
            metadatas=[{"source": name, "page": p, "sig": signature, "total": len(rows)} for p, _ in batch],
        )
    return f"{len(rows)} chunks"

def main():
    col = get_collection()
    files = [p for p in Path(DOCS_DIR).rglob("*") if p.suffix.lower() in {".pdf", ".docx", ".txt", ".md"}]
    present = {p.relative_to(DOCS_DIR).as_posix() for p in files}
    for meta in col.get(include=["metadatas"])["metadatas"]:    # fichiers supprimés
        if meta["source"] not in present:
            col.delete(where={"source": meta["source"]})
    for i, path in enumerate(files, 1):
        try:
            status = index_file(col, path)
        except Exception as e:
            status = f"ERREUR : {e}"
        print(f"[{i}/{len(files)}] {path.name} : {status}")
    print("Total dans l'index :", col.count())

if __name__ == "__main__":
    main()
