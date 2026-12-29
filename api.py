import json
from pathlib import Path
from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel
from starlette.middleware.trustedhost import TrustedHostMiddleware
from config import DOCS_DIR
from ingest import get_collection, index_file
from rag import answer, list_sources, retrieve
from studio import TOOLS, generate

app = FastAPI()
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"])
Path(DOCS_DIR).mkdir(exist_ok=True)

class Chat(BaseModel):
    question: str
    sources: list[str]
    history: list[dict] = []

class Studio(BaseModel):
    tool: int
    sources: list[str]

@app.get("/")
def home():
    return FileResponse(Path(__file__).parent / "web" / "index.html")

@app.get("/sources")
def sources():
    return list_sources()

@app.post("/upload")
def upload(file: UploadFile):
    name = Path(file.filename).name
    if Path(name).suffix.lower() not in {".pdf", ".docx", ".txt", ".md"}:
        raise HTTPException(400, "Format non pris en charge")
    path = Path(DOCS_DIR) / name
    path.write_bytes(file.file.read())
    return {"status": index_file(get_collection(), path)}

@app.post("/chat")
def chat(q: Chat):
    passages = retrieve(q.question, q.sources)
    def stream():   # 1re ligne : les extraits ; ensuite : la réponse
        yield json.dumps(passages, ensure_ascii=False) + "\n"
        yield from answer(q.question, passages, q.history)
    return StreamingResponse(stream(), media_type="text/plain; charset=utf-8")

@app.post("/studio")
def studio(s: Studio):
    if not s.sources:
        raise HTTPException(400, "Cochez au moins une source")
    return generate(list(TOOLS)[s.tool], s.sources)
