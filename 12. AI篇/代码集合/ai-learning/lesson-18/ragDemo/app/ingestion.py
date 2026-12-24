# 文档读取、清洗、切分、向量化、入库
import re
from pathlib import Path

import chromadb
from sentence_transformers import SentenceTransformer

EMBEDDING_MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

embedding_model = SentenceTransformer(EMBEDDING_MODEL_NAME)

chroma_client = chromadb.PersistentClient(path="./chroma_data")

collection = chroma_client.get_or_create_collection(
    name="company_knowledge", metadata={"hnsw:space": "cosine"}
)


def load_text(file_path: str) -> str:
    return Path(file_path).read_text(encoding="utf-8")


def clean_text(text: str) -> str:
    text = text.replace("\r\n", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def split_text(text: str, chunk_size: int = 500, overlap: int = 80) -> list[str]:

    if chunk_size <= 0 or not 0 <= overlap < chunk_size:
        raise ValueError("请检查 chunk_size 和 overlap 参数")

    chunks: list[str] = []
    start = 0

    while start < len(text):
        end = min(start + chunk_size, len(text))
        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end == len(text):
            break

        start = end - overlap

    return chunks


def index_document(file_path: str, document_id: str) -> int:

    raw_text = load_text(file_path)
    text = clean_text(raw_text)
    chunks = split_text(text)

    if not chunks:
        return 0

    embeddings = embedding_model.encode(chunks, normalize_embeddings=True).tolist()

    ids = [f"{document_id}-chunk-{index}" for index in range(len(chunks))]

    metadatas = [
        {
            "document_id": document_id,
            "source": Path(file_path).name,
            "chunk_index": index,
        }
        for index in range(len(chunks))
    ]

    collection.upsert(
        ids=ids, documents=chunks, embeddings=embeddings, metadatas=metadatas
    )

    return len(chunks)
