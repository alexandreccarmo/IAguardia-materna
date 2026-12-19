"""RAG híbrido local, com páginas e trechos verificáveis de documentos oficiais."""

import json
import re
import unicodedata
from pathlib import Path

import numpy as np
from pypdf import PdfReader
from rank_bm25 import BM25Okapi

from .config import ARTIFACTS, DATA
from .data import download_bytes, fingerprint, save_json

EMBEDDING_MODEL = "intfloat/multilingual-e5-small"


def normalize(text: str) -> str:
    """Normalização apenas para busca e conferência; preservo o original na citação."""
    return " ".join(
        unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower().split()
    )


def tokens(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", normalize(text))


def chunk_text(text: str, size: int = 1000, overlap: int = 150) -> list[str]:
    """Divido dentro de uma página; sobreposição preserva contexto sem misturar proveniências."""
    if size <= 0 or not 0 <= overlap < size:
        raise ValueError("Tamanho e sobreposição inválidos.")
    text = " ".join(text.split())
    chunks, start = [], 0
    while start < len(text):
        end = min(start + size, len(text))
        if end < len(text):
            boundary = text.rfind(" ", start + size // 2, end)
            if boundary > start:
                end = boundary
        chunks.append(text[start:end])
        if end == len(text):
            break
        start = max(start + 1, end - overlap)
    return chunks


def prepare_corpus(
    raw_dir: Path = DATA / "raw", output: Path = DATA / "knowledge/chunks.json"
) -> list[dict]:
    """Extraio o recorte declarado no manifesto e registro hashes dos arquivos efetivamente usados."""
    sources = json.loads((DATA / "sources.json").read_text())
    chunks, provenance = [], []
    raw_dir.mkdir(parents=True, exist_ok=True)
    for source in sources:
        path = raw_dir / source["file"]
        if not path.exists():
            payload = download_bytes(source["url"])
            if not payload.startswith(b"%PDF"):
                raise ValueError("O endereço da fonte não retornou um PDF.")
            path.write_bytes(payload)
        reader = PdfReader(path)
        provenance.append(
            {**source, "sha256": fingerprint(path), "total_pdf_pages": len(reader.pages)}
        )
        for first, last in source["pdf_pages"]:
            for page in range(first, last + 1):
                for number, text in enumerate(
                    chunk_text(reader.pages[page - 1].extract_text() or ""), 1
                ):
                    if len(text) < 80:
                        continue
                    chunks.append(
                        {
                            "id": f"{source['id']}_P{page}_T{number}",
                            "source_id": source["id"],
                            "title": source["title"],
                            "edition": source["edition"],
                            "url": source["url"],
                            "page": page,
                            "topic": source["topic"],
                            "text": text,
                        }
                    )
    save_json(output, chunks)
    save_json(output.parent / "provenance.json", provenance)
    return chunks


def embedding_model():
    """Baixo um modelo público na primeira execução; CPU basta para este corpus pequeno."""
    import torch
    from sentence_transformers import SentenceTransformer

    # Limito threads para estabilidade em CPUs e ambientes Colab/Docker pequenos.
    torch.set_num_threads(1)
    return SentenceTransformer(EMBEDDING_MODEL, device="cpu")


def build_index(chunks: list[dict], folder: Path = ARTIFACTS, encoder=None) -> dict:
    """Gero embeddings com prefixo passage, conforme o contrato do E5, e salvo FAISS sem pickle."""
    import faiss

    encoder = encoder or embedding_model()
    vectors = np.asarray(
        encoder.encode(
            ["passage: " + c["text"] for c in chunks],
            normalize_embeddings=True,
            show_progress_bar=True,
        ),
        dtype="float32",
    )
    index = faiss.IndexFlatIP(vectors.shape[1])
    index.add(vectors)
    folder.mkdir(parents=True, exist_ok=True)
    faiss.write_index(index, str(folder / "knowledge.faiss"))
    meta = {
        "embedding_model": EMBEDDING_MODEL,
        "chunks": len(chunks),
        "dimension": vectors.shape[1],
        "corpus_sha256": fingerprint(DATA / "knowledge/chunks.json"),
    }
    save_json(folder / "index.json", meta)
    return meta


class Retriever:
    """Combino os rankings por Reciprocal Rank Fusion (RRF); scores não medem certeza clínica."""

    def __init__(self, chunks: list[dict], index=None, encoder=None):
        if not chunks:
            raise ValueError("Base de conhecimento vazia.")
        self.chunks = chunks
        self.bm25 = BM25Okapi([tokens(c["text"]) for c in chunks])
        self.index = index
        self.encoder = encoder

    @classmethod
    def load(cls, hybrid: bool = True):
        path = DATA / "knowledge/chunks.json"
        if not path.exists():
            raise FileNotFoundError("Corpus não preparado. Execute: python -m guardia prepare")
        chunks = json.loads(path.read_text())
        if not hybrid:
            return cls(chunks)
        import faiss

        metadata = json.loads((ARTIFACTS / "index.json").read_text())
        if metadata["corpus_sha256"] != fingerprint(path):
            raise ValueError("O corpus mudou. Reconstrua o índice antes de consultar.")
        return cls(chunks, faiss.read_index(str(ARTIFACTS / "knowledge.faiss")), embedding_model())

    def search(self, query: str, k: int = 4, topic: str | None = None) -> list[dict]:
        if not query.strip() or k < 1:
            return []
        eligible = [i for i, c in enumerate(self.chunks) if topic is None or c["topic"] == topic]
        if not eligible:
            return []
        scores = self.bm25.get_scores(tokens(query))
        lexical = [
            i for i in sorted(eligible, key=lambda i: scores[i], reverse=True) if scores[i] > 0
        ][:20]
        rankings = [lexical]
        if self.index is not None:
            vector = np.asarray(
                self.encoder.encode(["query: " + query], normalize_embeddings=True), dtype="float32"
            )
            _, ids = self.index.search(vector, len(self.chunks))
            rankings.append([int(i) for i in ids[0] if i in eligible][:20])
        fused = {}
        for ranking in rankings:
            for rank, index in enumerate(ranking, 1):
                fused[index] = fused.get(index, 0) + 1 / (60 + rank)
        result, seen = [], set()
        for index in sorted(fused, key=fused.get, reverse=True):
            chunk = self.chunks[index]
            # Evito que vários trechos da mesma página ocupem todo o contexto.
            key = (chunk["source_id"], chunk["page"])
            if key not in seen:
                result.append({**chunk, "retrieval_score": round(fused[index], 6)})
                seen.add(key)
            if len(result) == k:
                break
        return result
