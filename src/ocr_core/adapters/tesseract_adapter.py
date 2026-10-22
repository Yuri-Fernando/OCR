"""Adapter Tesseract (pytesseract): imagem -> linhas com bbox (px) e confiança do próprio motor."""
from __future__ import annotations

import os
import shutil
from pathlib import Path

from ..errors import (
    CorruptInputError,
    MissingDependencyError,
    OcrEngineError,
    OcrLanguageUnavailableError,
)
from ..models import Block, Evidence

_WINDOWS_DEFAULT = Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe")


def resolve_tesseract_cmd(explicit: str | None = None) -> str | None:
    if explicit:
        return explicit if Path(explicit).is_file() else None
    found = shutil.which("tesseract")
    if found:
        return found
    if os.name == "nt" and _WINDOWS_DEFAULT.is_file():
        return str(_WINDOWS_DEFAULT)
    return None


class TesseractEngine:
    """Envolve pytesseract; falhas viram erros tipados, nunca texto vazio silencioso."""

    name = "tesseract"

    def __init__(self, lang: str = "auto", tesseract_cmd: str | None = None):
        cmd = resolve_tesseract_cmd(tesseract_cmd)
        if cmd is None:
            where = tesseract_cmd or "PATH / C:\\Program Files\\Tesseract-OCR"
            raise MissingDependencyError(f"binário do Tesseract não encontrado ({where})")
        try:
            import pytesseract
        except ImportError as exc:  # pragma: no cover - depende do ambiente
            raise MissingDependencyError(f"pytesseract não importável: {exc}") from exc
        pytesseract.pytesseract.tesseract_cmd = cmd
        self._pt = pytesseract
        try:
            self.version = str(pytesseract.get_tesseract_version())
            installed = set(pytesseract.get_languages(config=""))
        except Exception as exc:
            raise MissingDependencyError(f"Tesseract não executou: {exc}") from exc
        self.lang = self._resolve_lang(lang, installed)
        self.lang_note = None if lang != "auto" else f"ocr_lang=auto resolvido para '{self.lang}'"

    @staticmethod
    def _resolve_lang(lang: str, installed: set[str]) -> str:
        if lang == "auto":
            if {"por", "eng"} <= installed:
                return "por+eng"
            if "eng" in installed:
                return "eng"
            raise OcrLanguageUnavailableError(f"nenhum idioma utilizável instalado: {sorted(installed)}")
        missing = [code for code in lang.split("+") if code not in installed]
        if missing:
            raise OcrLanguageUnavailableError(f"idioma(s) {missing} não instalado(s); disponíveis: {sorted(installed)}")
        return lang

    def ocr_image(self, image, page: int, anchor_prefix: str, scale: float = 1.0, unit: str = "px") -> list[Block]:
        """OCR de uma imagem PIL. ``scale`` converte px -> unidade de saída (ex.: pt de PDF)."""
        try:
            data = self._pt.image_to_data(image, lang=self.lang, output_type=self._pt.Output.DICT)
        except Exception as exc:
            raise OcrEngineError(f"Tesseract falhou: {exc}", page=page) from exc

        lines: dict[tuple[int, int, int], list[int]] = {}
        for i, word in enumerate(data["text"]):
            if not str(word).strip():
                continue
            key = (data["block_num"][i], data["par_num"][i], data["line_num"][i])
            lines.setdefault(key, []).append(i)

        blocks = []
        for n, (_, idxs) in enumerate(sorted(lines.items()), start=1):
            x0 = min(data["left"][i] for i in idxs)
            y0 = min(data["top"][i] for i in idxs)
            x1 = max(data["left"][i] + data["width"][i] for i in idxs)
            y1 = max(data["top"][i] + data["height"][i] for i in idxs)
            confs = [float(data["conf"][i]) for i in idxs if float(data["conf"][i]) >= 0]
            blocks.append(
                Block(
                    block_id=f"p{page}-l{n}",
                    page=page,
                    kind="text",
                    text=" ".join(str(data["text"][i]).strip() for i in idxs),
                    bbox=[round(v * scale, 2) for v in (x0, y0, x1, y1)],
                    bbox_unit=unit,
                    evidence=Evidence(
                        method="ocr",
                        engine=f"tesseract {self.version}",
                        anchor=f"{anchor_prefix}:line:{n}",
                        confidence=round(sum(confs) / len(confs) / 100.0, 4) if confs else None,
                    ),
                )
            )
        return blocks


def open_image(path: Path):
    try:
        from PIL import Image
    except ImportError as exc:  # pragma: no cover
        raise MissingDependencyError(f"Pillow não importável: {exc}") from exc
    try:
        img = Image.open(path)
        img.load()
    except Exception as exc:
        raise CorruptInputError(f"imagem ilegível: {exc}") from exc
    return img
