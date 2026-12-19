"""Caminhos e configurações compartilhados entre aplicação, CLI e notebooks."""

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")
DATA = ROOT / "data"
ARTIFACTS = ROOT / "artifacts"
REPORTS = ROOT / "reports"
os.environ.setdefault("HF_HOME", str(ARTIFACTS / "hf_cache"))
os.environ.setdefault("MPLCONFIGDIR", str(ARTIFACTS / "mpl"))
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
os.environ.setdefault("OMP_NUM_THREADS", "1")
DISCLAIMER = (
    "Protótipo acadêmico. Sem validação clínica. A classificação reproduz rótulos de uma "
    "base de pesquisa e não é diagnóstico, prognóstico ou autorização de conduta. "
    "Toda decisão depende do profissional responsável. Use apenas casos fictícios na demonstração."
)


def runtime_dir() -> Path:
    """Crio a pasta gravável somente quando uma operação precisa persistir dados."""
    path = Path(os.getenv("GUARDIA_RUNTIME", str(ROOT / "runtime")))
    path.mkdir(parents=True, exist_ok=True)
    return path
