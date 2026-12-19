"""Azure Document Intelligence opcional: extraio texto, sem inferir ou preencher valores clínicos."""

import io
import os

from pypdf import PdfReader


def extract_document(payload: bytes, mode: str = "local") -> dict:
    if not payload or len(payload) > 4 * 1024 * 1024:
        raise ValueError("Envie um arquivo de até 4 MiB.")
    if mode == "local":
        if not payload.startswith(b"%PDF"):
            raise ValueError("Leitura local aceita PDF com texto. Para imagem, selecione Azure.")
        reader = PdfReader(io.BytesIO(payload))
        if len(reader.pages) > 2:
            raise ValueError("A demonstração aceita fichas de até duas páginas.")
        text = "\n".join(page.extract_text() or "" for page in reader.pages)
        return {
            "text": text,
            "provider": "pypdf (extração de texto, não OCR)",
            "warning": "Confira os campos manualmente. PDF escaneado pode não conter texto.",
        }
    if mode != "azure":
        raise ValueError("Modo de extração desconhecido.")
    if not (os.getenv("AZURE_DOCUMENT_ENDPOINT") and os.getenv("AZURE_DOCUMENT_KEY")):
        raise ValueError("Configure AZURE_DOCUMENT_ENDPOINT e AZURE_DOCUMENT_KEY.")
    from azure.ai.documentintelligence import DocumentIntelligenceClient
    from azure.core.credentials import AzureKeyCredential

    client = DocumentIntelligenceClient(
        os.environ["AZURE_DOCUMENT_ENDPOINT"],
        AzureKeyCredential(os.environ["AZURE_DOCUMENT_KEY"]),
        connection_timeout=15,
        read_timeout=60,
    )
    result = client.begin_analyze_document(
        "prebuilt-read",
        body=io.BytesIO(payload),
        pages="1-2",
        content_type="application/octet-stream",
    ).result(timeout=120)
    return {
        "text": result.content,
        "provider": "Azure Document Intelligence prebuilt-read",
        "warning": "Extração limitada às duas primeiras páginas. Revise números, unidades e negações.",
    }
