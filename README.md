# SecureMind AI

An Information Security chatbot that answers from your own PDF documents using Retrieval-Augmented Generation (RAG). It runs entirely on your computer with a free local AI model, and shows the document, page and passage behind each answer.

Documents always come first. If they do not contain the answer, the app answers from the AI model's general knowledge and labels it as general AI knowledge that may contain mistakes. Turn off **Answer topics outside my documents** in Settings for strict RAG, and it replies instead:

> I could not find sufficient information about this topic in the uploaded knowledge documents.

## Screenshots

| Welcome | Answer with sources |
| --- | --- |
| ![Welcome screen](docs/screenshots/welcome.jpg) | ![Answer with an expanded source](docs/screenshots/chat.jpg) |

| Dashboard | Knowledge base |
| --- | --- |
| ![Dashboard](docs/screenshots/dashboard.jpg) | ![Knowledge base panel](docs/screenshots/knowledge-base.jpg) |

| Question outside the documents |
| --- |
| ![Labelled general answer](docs/screenshots/general-answer.jpg) |

## Features

- Chat with streamed answers, follow-up questions, saved history, New Chat, Clear Chat and Stop
- Upload several PDFs at once, with processing status, duplicate detection and delete
- Expandable citations with document name, page number and the exact passage
- Dashboard with documents, chunks, questions asked, AI model and knowledge base status
- Labelled general answers for other topics, with a switch for documents-only mode
- Settings for the AI model, passages per answer and minimum match
- Responsive glassmorphism interface
- A 12-page starter PDF of security notes, so you can ask questions straight away

## Technology

| Part | Tools |
| --- | --- |
| Frontend | React, Vite, Tailwind CSS, Framer Motion, Lucide icons |
| Backend | Python 3.12, FastAPI, Uvicorn |
| PDF text and chunking | PyMuPDF, LangChain text splitter |
| Embeddings | Sentence Transformers, `all-MiniLM-L6-v2` |
| Vector database | ChromaDB |
| Chat history | SQLite |
| AI model | Ollama with `qwen2.5:1.5b` for documents and `llama3.2:3b` for other topics, or any OpenAI-compatible API |

## How RAG works here

A language model alone may invent answers. RAG makes it an open-book exam: the app first finds the right pages, then the model answers using only those pages.

```mermaid
flowchart LR
  subgraph Upload
    A[PDF] --> B[Extract text per page] --> C[Split into chunks] --> D[Create embeddings]
  end
  D --> E[(ChromaDB)]
  subgraph Question
    F[Question] --> G[Create embedding] --> H[Find similar chunks]
    H --> I[Chunks + question to the AI model] --> J[Answer + sources]
  end
  E --> H
```

1. **Extract.** PyMuPDF reads the text of each page.
2. **Chunk.** Each page is split into pieces of up to 900 characters. Neighbouring pieces overlap by up to 150 characters, so a sentence cut at a boundary is not lost.
3. **Embed.** Sentence Transformers turns each chunk into 384 numbers that represent its meaning. Similar meanings give similar numbers.
4. **Store.** ChromaDB saves the numbers with the text, document name and page.
5. **Retrieve.** The question is embedded in the same way. ChromaDB returns up to 3 of the closest chunks. Matches below 35% similarity, or much weaker than the best match, are ignored.
6. **Generate.** The model receives those chunks and the question, with instructions to use only the chunks.
7. **Cite.** The sources shown are the retrieved chunks themselves. A citation number that does not match a real chunk is removed.

If step 5 finds nothing, or the model reports that the chunks do not answer the question, RAG has no answer to give. The app then gives a labelled general answer without sources. In documents-only mode it returns the "not found" message.

## Architecture

The React frontend (port 5173) calls the FastAPI backend (port 8000). The backend uses ChromaDB and SQLite on disk, and Ollama (port 11434) for the AI model.

```text
securemind-ai/
├── backend/
│   ├── app/
│   │   ├── api/routes.py         HTTP endpoints
│   │   ├── core/                 settings and SQLite database
│   │   ├── models/schemas.py     request formats
│   │   ├── rag/                  PDF reading, vector store, prompt and citations
│   │   ├── services/             document processing, chat pipeline, AI model
│   │   └── main.py               application start
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   └── src/                      components, pages, hooks, services, styles
├── knowledge_base/               starter PDF
├── scripts/                      Ollama helper, starter PDF builder
├── tests/                        automated backend tests
├── setup.sh                      one-time setup
└── start.sh                      starts everything
```

## Install on macOS

You need [Node.js](https://nodejs.org) 22 or newer, [Python 3](https://www.python.org) and about 7 GB of free disk space.

```bash
./setup.sh
```

The script installs the Python and frontend packages and downloads the AI models.

**Ollama:** on macOS 14 or newer, first install it from [ollama.com/download](https://ollama.com/download) and open it once. Current Ollama releases do not support macOS 12 and 13, so there the script downloads version 0.11.11 into the project's `.runtime` folder and verifies its checksum.

## Run

```bash
./start.sh
```

- App: http://localhost:5173
- Backend: http://localhost:8000
- API documentation: http://localhost:8000/docs

Press Control + C to stop.

<details>
<summary>Start each part by hand</summary>

Use three terminal windows, each opened in the project folder.

```bash
ollama serve    # or .runtime/ollama/ollama serve
```

```bash
cd backend && .venv/bin/uvicorn app.main:app --reload --port 8000
```

```bash
cd frontend && npm run dev
```

</details>

## Add documents

Open **Knowledge Base**, then choose **Upload PDF** or drop files on the panel. Wait for the green **Ready** status and ask a question. PDFs must contain selectable text.

## Configuration

Defaults work without any configuration. To change them, copy `backend/.env.example` to `backend/.env`.

To use an API instead of Ollama, set `LLM_PROVIDER=openai`, `LLM_API_KEY`, `LLM_API_BASE_URL` and `LLM_API_MODEL`. The question, recent messages and retrieved passages are then sent to that provider. Git ignores `.env`, so keys are not committed.

You can choose other installed Ollama models in **Settings**. Two models are used because a small one reads passages about twice as fast, while a larger one knows more facts.

## Tests

```bash
backend/.venv/bin/python -m pytest tests
```

The tests use real PDF extraction, embeddings and ChromaDB with a temporary data folder. Only the AI model is replaced, so Ollama is not needed.

## Limitations

- Without a supported GPU the models run on the processor. On a 2017 Intel MacBook Pro, answers start within about 10 seconds and take 10 to 45 seconds to finish.
- A small local model can still misread a passage. Check the sources.
- General answers have no sources and can be wrong. Use documents-only mode when accuracy matters most.
- Scanned PDFs are rejected because there is no OCR. Diagrams and images are not read.
- The app is made for one person on one computer. It has no login, so do not expose it to the internet.
- The embedding model works best with English.

## License

[MIT](LICENSE)
