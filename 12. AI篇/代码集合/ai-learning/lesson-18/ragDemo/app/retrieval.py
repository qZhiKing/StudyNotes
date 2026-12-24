# 用户问题向量化、向量检索
from ragDemo.app.ingestion import collection, embedding_model


def retrieve(question: str, top_k: int = 3) -> list[dict]:

    query_vector = embedding_model.encode([question], normalize_embeddings=True)[0]

    result = collection.query(
        query_embeddings=[query_vector.tolist()],
        n_results=top_k,
        include=["documents", "metadatas", "distances"],
    )
    print(result)

    documents = result.get("documents", [[]])[0] or []
    metadatas = result.get("metadatas", [[]])[0] or []
    distances = result.get("distances", [[]])[0] or []

    items = []

    for document, metadata, distance in zip(documents, metadatas, distances):
        items.append({"content": document, "metadata": metadata, "distance": distance})

    return items
