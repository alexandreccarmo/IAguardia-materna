"""Redução de identificadores para demonstração; não prometo anonimização completa."""

import re


def redact(text: str) -> str:
    """Removo padrões conhecidos sem apagar pressão, glicemia ou outros números clínicos."""
    patterns = [
        r"\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b",
        r"\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b",
        r"(?<!\d)(?:\+55\s*)?(?:\(\d{2}\)|\b\d{2})\s*9?\d{4}[-\s]?\d{4}(?!\d)",
        r"(?i)\b(?:nome|endereço|endereco|prontu[aá]rio)\s*:\s*[^;\n]+",
    ]
    for pattern in patterns:
        text = re.sub(pattern, "[IDENTIFICADOR REMOVIDO]", text)
    return text
