

# Findings
- **Understanding** LangChain orchestrates LLM workflows so applications can retrieve proprietary knowledge and execute actions, keeping responses grounded in your data.
- **Core pipeline** includes ingesting raw sources, chunking them, embedding into a vector DB such as Pinecone, retrieving relevant context for each user query, and composing the final LLM answer.

# Basic Process
- **Ingest data** Gather PDFs, docs, DB dumps, etc. Load them via LangChain loaders (e.g., `DirectoryLoader`), normalize text, store metadata (source, page, tags).
- **Chunk text** Use `RecursiveCharacterTextSplitter` (or other splitters) to create overlapping chunks sized ~500-1000 tokens; store metadata for traceability.
- **Create embeddings** Choose an embedding model (`OpenAIEmbeddings`, `HuggingFaceEmbeddings`). Generate vectors for each chunk.
- **Persist vectors** Initialize Pinecone index (dimension must match embedding). Upsert vectors with ids + metadata.
- **Serve queries** Combine components in a chain:
  - `RetrievalQAWithSourcesChain` or custom chain.
  - Retriever performs similarity search in Pinecone (e.g., `similarity_search(query, k=4)`).
  - LLM receives `question + retrieved context` using a prompt template (e.g., `StuffDocumentsChain` or `RefineChain`).
- **Respond & iterate** LLM outputs answer plus citations. Optionally log interactions, update index when documents change.

# Project Outline
- **Phase 1 – Setup**
  - Configure `.env` with `OPENAI_API_KEY`, `PINECONE_API_KEY`, `PINECONE_ENVIRONMENT`.
  - Install `langchain`, `pinecone-client`, `openai`, `python-dotenv`.
- **Phase 2 – Data Pipeline Script (`ingest.py`)**
  - Load documents, split into chunks, embed, and upsert to Pinecone.
  - Persist chunk metadata (source/page ids) to enable references later.
- **Phase 3 – Retrieval App (`app.py`)**
  - Instantiate Pinecone retriever via `VectorStoreRetriever`.
  - Define prompt template injecting retrieved chunks.
  - Build `RetrievalQA` chain (LLM: `ChatOpenAI` with temperature 0-0.2).
  - Expose CLI or API endpoint returning answers plus top metadata.
- **Phase 4 – Enhancements**
  - Add conversation memory, streaming responses, and feedback loop to re-rank results.

# Visual Flow
```mermaid
flowchart TD
    A[Raw Docs / Data Sources] --> B[Loaders\n(e.g., DirectoryLoader)]
    B --> C[Text Splitter\nRecursiveCharacterTextSplitter]
    C --> D[Chunks + Metadata]
    D --> E[Embedding Model\n(OpenAIEmbeddings)]
    E --> F[Pinecone Vector Index\nUpsert vectors]
    G[User Question] --> H[Retriever\n(similarity search k=4)]
    F --> H
    H --> I[Prompt Template\n(context + question)]
    I --> J[LLM\n(ChatOpenAI)]
    J --> K[Final Answer\nwith citations/actions]
```

**Status** Provided conceptual explanation, outlined a project, and included a visual flow.