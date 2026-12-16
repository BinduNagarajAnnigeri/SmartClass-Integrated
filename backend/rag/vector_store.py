from pathlib import Path
import chromadb
from rag.document_loader import load_documents_from_folder


class PolicyVectorStore:
    def __init__(self, persist_dir: str | Path = "chroma_db", collection_name: str = "smartclass_rules"):
        self.persist_dir = str(persist_dir)
        self.collection_name = collection_name
        self.client = chromadb.PersistentClient(path=self.persist_dir)
        self.collection = self.client.get_or_create_collection(name=self.collection_name)

    def index_folder(self, docs_folder: str | Path) -> int:
        records = load_documents_from_folder(docs_folder)
        if not records:
            return 0

        ids = [r["id"] for r in records]
        documents = [r["text"] for r in records]
        metadatas = [r["metadata"] for r in records]

        self.collection.upsert(ids=ids, documents=documents, metadatas=metadatas)
        return len(records)

    def query(self, query_text: str, n_results: int = 4) -> list[dict]:
        count = self.collection.count()
        if count == 0:
            return []

        res = self.collection.query(
            query_texts=[query_text],
            n_results=min(n_results, count),
        )
        docs = res.get("documents", [[]])[0]
        metas = res.get("metadatas", [[]])[0]
        return [
            {"text": doc, "metadata": meta or {}}
            for doc, meta in zip(docs, metas)
        ]
