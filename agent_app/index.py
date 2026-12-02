"""Load, chunk, and embed the corpus into an on-disk Qdrant collection, and return a retriever."""

from pathlib import Path

from langchain_openai import OpenAIEmbeddings
from langchain_qdrant import QdrantVectorStore
from langchain_community.document_loaders import TextLoader
from langchain_text_splitters import MarkdownHeaderTextSplitter, RecursiveCharacterTextSplitter
from langchain_core.retrievers import BaseRetriever
from qdrant_client import QdrantClient
from qdrant_client.http.models import Distance, VectorParams

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
QDRANT_PATH = Path(__file__).resolve().parent.parent / "qdrant_storage"  # on-disk, gitignored
DEBUG_PATH = Path(__file__).resolve().parent.parent / "debug_output"  # for debugging purposes

# gpt-5.4-mini: strong tool-calling, fast + cheap for repeated runs.
# (gpt-5.6-luna/terra are reasoning-only and can't tool-call over chat completions.)
CHAT_MODEL = "gpt-5.4-mini"
EMBEDDING_MODEL = "text-embedding-3-small"

COLLECTION_NAME = "genshin_timeline"


def character_chunk(documents):
    """Basic chunking on characters like \n and whitespace."""
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=100)
    return text_splitter.split_documents(documents)


def semantic_chunk(documents):
    """Chunk based on Markdown metadata headers (which I manually annotated the corpus with).
    Only support `documents` lists with a single document in it."""
    corpus = documents[0].page_content

    # Split by era and nation
    headers = [
        ("##", "era"),
        ("###", "nation"),
        ("####", "subarea"),
    ]
    section_splitter = MarkdownHeaderTextSplitter(
        headers_to_split_on=headers,
        strip_headers=False
    )
    return section_splitter.split_text(corpus)


def build_retriever(corpus_path: Path, k: int = 3) -> BaseRetriever:
    """Chunk and embed the corpus into Qdrant (only if not already stored) and return a retriever.

    Chunks are split by header first (to attach era/nation metadata), then by character
    count, and each is stamped with a `chunk_id` so answers can cite their sources.

    Delete `qdrant_storage/` after changing the corpus, chunking, or embedding model so the
    collection is rebuilt. On-disk Qdrant allows only one client (server process) at a time.

    Args:
        corpus_path: the .txt file to index.
        k: how many chunks the retriever returns per query.

    Returns:
        A LangChain retriever over the Qdrant collection.
    """
    # Load documents
    loader = TextLoader(corpus_path)
    documents = loader.load()

    # Chunk documents
    chunks = semantic_chunk(documents)
    chunks = character_chunk(chunks)

    for i, chunk in enumerate(chunks):
        chunk.metadata["chunk_id"] = i

    # DEBUG: Write to file
    # DEBUG_PATH.mkdir(exist_ok=True)
    # with open(DEBUG_PATH / "GenshinTimelineChunks.txt", "w", encoding="utf-8") as f:
    #     for chunk in chunks:
    #         f.write(f"[source chunk_id={chunk.metadata['chunk_id']}]\n{chunk.page_content}\n\n")

    # Prepare chunk embedding
    embedding_model = OpenAIEmbeddings(model=EMBEDDING_MODEL)
    qdrant_client = QdrantClient(path=QDRANT_PATH)

    # Check that qdrant file exists
    if not qdrant_client.collection_exists(collection_name=COLLECTION_NAME):
        embedding_dimension = len(embedding_model.embed_query("test"))
        vector_config = VectorParams(size=embedding_dimension, distance=Distance.COSINE)
        qdrant_client.create_collection(collection_name=COLLECTION_NAME, vectors_config=vector_config)
    
    vector_store = QdrantVectorStore(
        client=qdrant_client,
        collection_name=COLLECTION_NAME,
        embedding=embedding_model
    )

    # Check that qdrant file contains embeddings
    if qdrant_client.count(collection_name=COLLECTION_NAME).count == 0:
        vector_store.add_documents(chunks)
        print(f"Embedded and stored {len(chunks)} chunks in {COLLECTION_NAME}.")
    else:
        print(f"Loaded {COLLECTION_NAME} from disk; embedding skipped.")

    return vector_store.as_retriever(search_kwargs={"k": k})
