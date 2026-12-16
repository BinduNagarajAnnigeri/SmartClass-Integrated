from pathlib import Path
from pypdf import PdfReader


def chunk_text(text: str, chunk_size: int = 600, overlap: int = 100) -> list[str]:
    cleaned = " ".join(text.split())
    if not cleaned:
        return []
    chunks = []
    start = 0
    length = len(cleaned)
    while start < length:
        end = min(start + chunk_size, length)
        chunks.append(cleaned[start:end])
        if end >= length:
            break
        start = max(0, end - overlap)
    return chunks


def load_documents_from_folder(folder_path: str | Path) -> list[dict]:
    folder = Path(folder_path)
    if not folder.exists():
        return []

    records = []
    for file_path in sorted(folder.rglob("*")):
        if not file_path.is_file():
            continue
        suffix = file_path.suffix.lower()
        content = ""

        if suffix in {".txt", ".md"}:
            content = file_path.read_text(encoding="utf-8", errors="ignore")
        elif suffix == ".pdf":
            reader = PdfReader(str(file_path))
            pages = [page.extract_text() or "" for page in reader.pages]
            content = "\n".join(pages)
        else:
            continue

        for idx, chunk in enumerate(chunk_text(content)):
            records.append({
                "id": f"{file_path.stem}_{idx}",
                "text": chunk,
                "metadata": {
                    "source": file_path.name,
                    "chunk_index": idx,
                },
            })

    return records
