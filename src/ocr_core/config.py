"""Configuração de extração e seu hash canônico (parte da chave de idempotência)."""
from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass

ENGINES = ("auto", "pymupdf", "tesseract", "docling")

# Campos que dependem só da máquina (caminho de binário) não mudam o resultado
# semântico e ficam fora do hash; a versão medida do motor vai para a proveniência.
_MACHINE_ONLY_FIELDS = {"tesseract_cmd"}


@dataclass(frozen=True)
class ExtractionConfig:
    engine: str = "auto"
    # "auto" usa por+eng se instalado, senão eng — o idioma efetivo fica na proveniência.
    ocr_lang: str = "auto"
    max_pages: int | None = None
    ocr_scanned_pages: bool = True
    ocr_dpi: int = 300
    tesseract_cmd: str | None = None
    tenant_id: str = "local"

    def validate(self) -> list[str]:
        problems = []
        if self.engine not in ENGINES:
            problems.append(f"engine '{self.engine}' inválida (use {', '.join(ENGINES)})")
        if self.max_pages is not None and self.max_pages < 1:
            problems.append("max_pages deve ser >= 1")
        if not 72 <= self.ocr_dpi <= 1200:
            problems.append("ocr_dpi deve estar entre 72 e 1200")
        if not self.tenant_id:
            problems.append("tenant_id vazio")
        return problems

    def hashed_fields(self) -> dict:
        return {k: v for k, v in asdict(self).items() if k not in _MACHINE_ONLY_FIELDS}

    def config_hash(self) -> str:
        canonical = json.dumps(self.hashed_fields(), sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()
