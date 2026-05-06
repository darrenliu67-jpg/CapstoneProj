"""
RAG Ingestion Module
--------------------
Loads IT policy and FAQ markdown files into ChromaDB using OpenAI embeddings.
This module is called once at app startup to populate the vector store.
"""

import os
import hashlib
from pathlib import Path

import chromadb
from chromadb.utils import embedding_functions
from langchain_text_splitters import MarkdownHeaderTextSplitter, RecursiveCharacterTextSplitter


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

DATA_DIR = Path(__file__).parent.parent / "data"
CHROMA_PERSIST_DIR = Path(__file__).parent.parent / ".chroma_db"
COLLECTION_NAME = "it_knowledge_base"

# Documents to ingest — add new files here as the knowledge base grows
KNOWLEDGE_BASE_FILES = [
    DATA_DIR / "it_onboarding_policy.md",
    DATA_DIR / "it_faq.md",
]


def _get_embedding_function():
    """Returns an OpenAI embedding function for ChromaDB."""
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise EnvironmentError("OPENAI_API_KEY environment variable is not set.")
    return embedding_functions.OpenAIEmbeddingFunction(
        api_key=api_key,
        model_name="text-embedding-3-small",
    )


def _split_markdown(text: str, source_name: str) -> list[dict]:
    """
    Splits a markdown document into semantically meaningful chunks.

    Strategy:
    1. Split on markdown headers (##, ###) to keep sections together.
    2. Further split large sections with RecursiveCharacterTextSplitter.
    Returns a list of dicts with 'text' and 'metadata'.
    """
    # First pass: split on headers to keep sections cohesive
    header_splitter = MarkdownHeaderTextSplitter(
        headers_to_split_on=[("##", "section"), ("###", "subsection")],
        strip_headers=False,
    )
    header_chunks = header_splitter.split_text(text)

    # Second pass: ensure no chunk exceeds the token window
    char_splitter = RecursiveCharacterTextSplitter(
        chunk_size=800,
        chunk_overlap=100,
        separators=["\n\n", "\n", ". ", " "],
    )

    final_chunks: list = []
    for chunk in header_chunks:
        sub_chunks = char_splitter.split_text(chunk.page_content)
        for sub in sub_chunks:
            if sub.strip():
                # Carry forward the section metadata for better retrieval context
                meta = {
                    "source": source_name,
                    "section": chunk.metadata.get("section", "General"),
                    "subsection": chunk.metadata.get("subsection", ""),
                }
                final_chunks.append({"text": sub, "metadata": meta})

    return final_chunks


def _stable_id(text: str, source: str, index: int) -> str:
    """Generates a deterministic document ID so re-ingestion is idempotent."""
    content = f"{source}_{index}_{text[:64]}"
    return hashlib.md5(content.encode()).hexdigest()


def load_knowledge_base(force_reload: bool = False) -> chromadb.Collection:
    """
    Loads all knowledge base documents into ChromaDB and returns the collection.

    Args:
        force_reload: If True, deletes and re-creates the collection even if
                      it already contains documents (useful during development).

    Returns:
        The ChromaDB collection ready for querying.
    """
    client = chromadb.PersistentClient(path=str(CHROMA_PERSIST_DIR))
    embed_fn = _get_embedding_function()

    # Check if collection already exists and is populated
    # In ChromaDB v0.6+, list_collections() returns names (strings) directly
    existing_collections = client.list_collections()
    if COLLECTION_NAME in existing_collections and not force_reload:
        collection = client.get_collection(
            name=COLLECTION_NAME,
            embedding_function=embed_fn,
        )
        if collection.count() > 0:
            print(f"[RAG] Using existing ChromaDB collection '{COLLECTION_NAME}' "
                  f"({collection.count()} chunks).")
            return collection
        # Collection exists but is empty — fall through to ingest
        client.delete_collection(COLLECTION_NAME)

    if force_reload and COLLECTION_NAME in existing_collections:
        client.delete_collection(COLLECTION_NAME)
        print(f"[RAG] Force-reloading: deleted existing collection '{COLLECTION_NAME}'.")

    collection = client.create_collection(
        name=COLLECTION_NAME,
        embedding_function=embed_fn,
        metadata={"hnsw:space": "cosine"},  # cosine similarity for semantic search
    )

    all_texts, all_ids, all_metadatas = [], [], []

    for doc_path in KNOWLEDGE_BASE_FILES:
        if not doc_path.exists():
            print(f"[RAG] Warning: {doc_path} not found, skipping.")
            continue

        raw_text = doc_path.read_text(encoding="utf-8")
        chunks = _split_markdown(raw_text, source_name=doc_path.name)

        for i, chunk in enumerate(chunks):
            all_texts.append(chunk["text"])
            all_metadatas.append(chunk["metadata"])
            all_ids.append(_stable_id(chunk["text"], doc_path.name, i))

        print(f"[RAG] Ingested {len(chunks)} chunks from '{doc_path.name}'.")

    if all_texts:
        # ChromaDB add() handles embedding via the embedding_function set on the collection
        collection.add(
            documents=all_texts,
            metadatas=all_metadatas,
            ids=all_ids,
        )
        print(f"[RAG] Total chunks in knowledge base: {collection.count()}")

    return collection


def query_knowledge_base(collection: chromadb.Collection, query: str, n_results: int = 3) -> str:
    """
    Performs a semantic search against the knowledge base.

    Args:
        collection: The ChromaDB collection to search.
        query: The user's natural language question.
        n_results: Number of most-relevant chunks to retrieve.

    Returns:
        A single formatted string containing the retrieved context,
        ready to be injected into an LLM prompt.
    """
    if collection.count() == 0:
        return "No knowledge base content available."

    results = collection.query(
        query_texts=[query],
        n_results=min(n_results, collection.count()),
        include=["documents", "metadatas", "distances"],
    )

    docs = results["documents"][0]
    metas = results["metadatas"][0]
    distances = results["distances"][0]

    # Filter out chunks with poor similarity (cosine distance > 0.7)
    context_parts = []
    for doc, meta, dist in zip(docs, metas, distances):
        if dist < 0.7:  # lower distance = more similar
            source_label = f"[Source: {meta['source']} | Section: {meta.get('section', 'N/A')}]"
            context_parts.append(f"{source_label}\n{doc}")

    if not context_parts:
        return "No sufficiently relevant information found in the knowledge base."

    return "\n\n---\n\n".join(context_parts)
