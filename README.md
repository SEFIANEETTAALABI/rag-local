# 📚 Mon cahier intelligent : RAG local type NotebookLM

Interrogez vos documents (PDF, DOCX, TXT, MD) avec un modèle exécuté **sur votre machine**. Après le téléchargement des modèles et des dépendances, vos documents ne sont envoyés à aucun service externe.

## ✨ Fonctionnalités

- Import de plusieurs documents et choix des sources
- Chat en streaming avec citations et extraits consultables
- Studio : fiches, carte mentale, quiz et FAQ

## 🏗️ Architecture

```mermaid
flowchart LR
    UI["Interface web<br/>web/index.html"] <--> API["FastAPI<br/>api.py"]
    API --> ING["Ingestion<br/>ingest.py"]
    API --> RAG["Recherche et réponse<br/>rag.py"]
    API --> STU["Studio<br/>studio.py"]
    STU --> RAG
    ING --> DB[("ChromaDB<br/>index/")]
    RAG --> DB
    ING --> EMB["Ollama : bge-m3"]
    RAG --> EMB
    RAG --> LLM["Ollama : qwen3.5:4b"]
    STU --> LLM
```

## ⚙️ Fonctionnement

### 1. Indexation d'un document

```mermaid
flowchart LR
    A[Fichier] --> B[Lecture du texte] --> C[Nettoyage] --> D[Découpage] --> E[Embeddings] --> F[(ChromaDB)]
```

- Le texte est découpé en passages d'environ 900 caractères, avec un chevauchement pour garder le contexte.
- Chaque passage est transformé en vecteur et stocké avec son fichier et sa page.
- Un fichier inchangé n'est pas réindexé.

### 2. Question dans le chat

```mermaid
sequenceDiagram
    participant U as Utilisateur
    participant A as API
    participant D as ChromaDB
    participant O as Ollama
    U->>A: Question et sources cochées
    A->>O: Embedding de la question
    O-->>A: Vecteur
    A->>D: Recherche des 5 passages les plus proches
    D-->>A: Passages et scores
    A->>O: Consignes, passages et question
    O-->>A: Réponse en streaming
    A-->>U: Réponse avec citations [1], [2]
```

Les passages sous le seuil `MIN_SCORE` sont écartés. S'il n'en reste aucun, le chat le signale sans interroger le modèle.

### 3. Studio

Des extraits répartis dans chaque source cochée sont envoyés au modèle, qui répond en JSON. L'interface les affiche en fiches, carte mentale, quiz ou FAQ.

## 🚀 Installation

Prérequis : Python 3.10 et [Ollama](https://ollama.com).

```powershell
ollama pull bge-m3
ollama pull qwen3.5:4b
py -3.10 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt fastapi uvicorn python-multipart
.\.venv\Scripts\python.exe -m uvicorn api:app --port 8000
```

Ouvrez http://localhost:8000.

Pour indexer en lot les fichiers placés dans `documents/` :

```powershell
.\.venv\Scripts\python.exe ingest.py
```

## 📁 Structure

| Fichier | Rôle |
|---|---|
| `config.py` | Modèles et paramètres |
| `ingest.py` | Lecture, découpage et indexation |
| `rag.py` | Recherche et génération de la réponse |
| `studio.py` | Fiches, carte mentale, quiz, FAQ |
| `api.py` | API FastAPI |
| `web/index.html` | Interface animée |
| `app.py` | Interface Streamlit alternative |

## ⚠️ Limites

- Pas d'OCR : les PDF scannés ne sont pas lus.
- Le Studio et les résumés utilisent des extraits, pas l'intégralité des documents.
- La recherche ne tient compte que de la dernière question.
- Un petit modèle peut se tromper : vérifiez les réponses avec les sources.
- Prévu pour un usage local : l'API n'a pas d'authentification.
