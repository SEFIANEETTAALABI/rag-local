# RAG local

1. Installer Python 3.10+ et Ollama (https://ollama.com).
2. `ollama pull bge-m3` puis `ollama pull qwen3.5:4b`
3. `python -m pip install -r requirements.txt`
4. Copier vos fichiers (.pdf, .docx, .txt, .md) dans `documents/`
5. `python ingest.py`
6. `python -m streamlit run app.py --server.address localhost --browser.gatherUsageStats false`

Utiliser le même `python` pour les étapes 3, 5 et 6.
