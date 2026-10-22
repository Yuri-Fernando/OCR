"""Taxonomia de erros do motor documental.

Cada erro carrega um ``reason_code`` estável (contrato com consumidores). Nenhum caminho de
erro produz texto substituto: o erro é registrado e o documento/página fica FAILED.
"""
from __future__ import annotations

# Códigos estáveis — consumidores (Central Cognitiva, repositórios externos) dependem deles.
REASON_CODES = {
    "INPUT_NOT_FOUND": "arquivo de entrada não existe",
    "UNSUPPORTED_FORMAT": "formato não suportado pelo motor/engine escolhido",
    "CORRUPT_INPUT": "arquivo não pôde ser aberto/decodificado",
    "ENCRYPTED_INPUT": "documento protegido por senha",
    "INVALID_CONFIG": "configuração inválida",
    "MISSING_DEPENDENCY": "biblioteca ou binário necessário ausente",
    "OCR_LANGUAGE_UNAVAILABLE": "idioma de OCR solicitado não instalado",
    "OCR_ENGINE_ERROR": "o motor de OCR falhou durante a execução",
    "NO_TEXT_LAYER": "página sem camada de texto e OCR desabilitado",
    "NO_TEXT_FOUND": "OCR executou, mas não encontrou texto",
    "TABLE_EXTRACTION_FAILED": "falha ao exportar uma tabela",
    "PARSER_ERROR": "erro inesperado do parser",
}


class OcrCoreError(Exception):
    """Erro tipado do motor documental."""

    reason_code = "PARSER_ERROR"

    def __init__(self, message: str, *, page: int | None = None, reason_code: str | None = None):
        super().__init__(message)
        self.page = page
        if reason_code is not None:
            self.reason_code = reason_code
        if self.reason_code not in REASON_CODES:
            raise ValueError(f"reason_code desconhecido: {self.reason_code}")


class InputNotFoundError(OcrCoreError):
    reason_code = "INPUT_NOT_FOUND"


class UnsupportedFormatError(OcrCoreError):
    reason_code = "UNSUPPORTED_FORMAT"


class CorruptInputError(OcrCoreError):
    reason_code = "CORRUPT_INPUT"


class EncryptedInputError(OcrCoreError):
    reason_code = "ENCRYPTED_INPUT"


class InvalidConfigError(OcrCoreError):
    reason_code = "INVALID_CONFIG"


class MissingDependencyError(OcrCoreError):
    reason_code = "MISSING_DEPENDENCY"


class OcrLanguageUnavailableError(OcrCoreError):
    reason_code = "OCR_LANGUAGE_UNAVAILABLE"


class OcrEngineError(OcrCoreError):
    reason_code = "OCR_ENGINE_ERROR"
