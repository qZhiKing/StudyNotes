import re
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


def load_text_file(file_path: str) -> str:
    path = BASE_DIR / file_path
    return path.read_text(encoding="utf-8")


def clean_text(text: str) -> str:
    text = text.replace("\r\n", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


def split_text(text: str, chunk_size: int = 20, overlap: int = 10) -> list[str]:

    if chunk_size <= 0:
        raise ValueError("chunk_size 必须大于 0")

    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlap 必须满足 0 <= overlap < chunk_size")

    chunks = []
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


text = load_text_file("rag-demo/data/leave_policy.txt")
print(split_text(clean_text(text)))
