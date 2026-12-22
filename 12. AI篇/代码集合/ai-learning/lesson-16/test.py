import numpy as np


def cosine_similarity(a, b):
    a = np.array(a)
    b = np.array(b)

    dot_product = np.dot(a, b)

    norm_a = np.linalg.norm(a)
    norm_b = np.linalg.norm(b)

    if norm_a == 0 or norm_b == 0:
        raise ValueError("零向量无法计算余弦相似度")

    return dot_product / (norm_a * norm_b)


vector_a = [1, 2]
vector_b = [2, 4]

result = cosine_similarity(vector_a, vector_b)

print(result)


def normalize(vector):
    vector = np.array(vector, dtype=float)

    norm = np.linalg.norm(vector)

    if norm == 0:
        raise ValueError("零向量不能归一化")

    return vector / norm


vector = [3, 4]

print(normalize(vector))
