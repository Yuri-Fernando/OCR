"""ocr_core — motor documental local e reutilizável do repositório OCR.

API pública::

    from ocr_core import extract, ExtractionConfig, Status
    result = extract("desenho.pdf", ExtractionConfig(max_pages=5))
    result.status, result.blocks, result.to_dict()

Contrato de saída: ``schemas/document_result.schema.json`` (``ocr-core/document-result/1.0.0``).
"""
__version__ = "0.1.0"
# Versão lógica do pipeline: muda quando a saída para a mesma entrada pode mudar.
PIPELINE_VERSION = "ocr-core-pipeline/1"

from .config import ExtractionConfig  # noqa: E402
from .errors import OcrCoreError  # noqa: E402
from .extract import extract  # noqa: E402
from .models import SCHEMA_VERSION, DocumentResult, Status  # noqa: E402

__all__ = ["extract", "ExtractionConfig", "DocumentResult", "Status", "OcrCoreError",
           "SCHEMA_VERSION", "PIPELINE_VERSION", "__version__"]
