from __future__ import annotations

import argparse
import base64
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from collections import deque
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Iterator, Optional

import numpy as np
from PIL import Image, ImageColor, ImageDraw, ImageFont
from lxml import etree


EMU_PER_INCH = 914400
DEFAULT_DPI = 96
DEFAULT_SCALE = 0.25
DEFAULT_MIN_LINE_LEN = 18
DEFAULT_BOX_DILATE = 3
IMAGE_ANALYSIS_SCALE = 0.5

NS_PPT = {
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "c": "http://schemas.openxmlformats.org/drawingml/2006/chart",
}

NS_W = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}


@dataclass
class BBox:
    x1: float
    y1: float
    x2: float
    y2: float

    @property
    def width(self) -> float:
        return max(0.0, self.x2 - self.x1)

    @property
    def height(self) -> float:
        return max(0.0, self.y2 - self.y1)

    @property
    def cx(self) -> float:
        return (self.x1 + self.x2) / 2.0

    @property
    def cy(self) -> float:
        return (self.y1 + self.y2) / 2.0

    def to_list(self) -> list[float]:
        return [float(self.x1), float(self.y1), float(self.x2), float(self.y2)]

    def expand(self, pad: float, max_w: Optional[float] = None, max_h: Optional[float] = None) -> "BBox":
        x1 = self.x1 - pad
        y1 = self.y1 - pad
        x2 = self.x2 + pad
        y2 = self.y2 + pad
        if max_w is not None:
            x1 = max(0.0, x1)
            x2 = min(max_w, x2)
        if max_h is not None:
            y1 = max(0.0, y1)
            y2 = min(max_h, y2)
        return BBox(x1, y1, x2, y2)

    def contains(self, other: "BBox", margin: float = 0.0) -> bool:
        return (
            other.x1 >= self.x1 - margin
            and other.y1 >= self.y1 - margin
            and other.x2 <= self.x2 + margin
            and other.y2 <= self.y2 + margin
        )

    def intersects(self, other: "BBox", margin: float = 0.0) -> bool:
        return not (
            self.x2 < other.x1 - margin
            or self.x1 > other.x2 + margin
            or self.y2 < other.y1 - margin
            or self.y1 > other.y2 + margin
        )

    def distance_to(self, other: "BBox") -> float:
        dx = max(other.x1 - self.x2, self.x1 - other.x2, 0.0)
        dy = max(other.y1 - self.y2, self.y1 - other.y2, 0.0)
        return math.hypot(dx, dy)


@dataclass
class TextSpan:
    text: str
    bbox: BBox
    font_size: float | None = None
    confidence: float | None = None


@dataclass
class Node:
    id: str
    role: str
    bbox: BBox
    text: str
    fill: str = "#ffffff"
    stroke: str = "#000000"
    stroke_width: float = 2.0
    radius: float = 12.0
    text_color: str = "#111111"
    font_size: float = 18.0
    align: str = "center"
    meta: dict[str, Any] = field(default_factory=dict)


@dataclass
class Connector:
    id: str
    points: list[list[float]]
    kind: str = "arrow"
    stroke: str = "#222222"
    stroke_width: float = 2.0
    dashed: bool = False
    arrow_end: bool = True
    meta: dict[str, Any] = field(default_factory=dict)


@dataclass
class PageModel:
    index: int
    width: int
    height: int
    source_kind: str
    title: str | None = None
    nodes: list[Node] = field(default_factory=list)
    connectors: list[Connector] = field(default_factory=list)
    text_spans: list[TextSpan] = field(default_factory=list)
    images: list[dict[str, Any]] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class DocumentModel:
    source_path: str
    source_kind: str
    created_at: str
    pages: list[PageModel]
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "source_path": self.source_path,
            "source_kind": self.source_kind,
            "created_at": self.created_at,
            "metadata": self.metadata,
            "pages": [page_to_dict(p) for p in self.pages],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "DocumentModel":
        pages = [page_from_dict(p) for p in data.get("pages", [])]
        return cls(
            source_path=data.get("source_path", ""),
            source_kind=data.get("source_kind", "unknown"),
            created_at=data.get("created_at", ""),
            pages=pages,
            metadata=data.get("metadata", {}) or {},
        )


def page_to_dict(page: PageModel) -> dict[str, Any]:
    return {
        "index": page.index,
        "width": page.width,
        "height": page.height,
        "source_kind": page.source_kind,
        "title": page.title,
        "nodes": [node_to_dict(n) for n in page.nodes],
        "connectors": [connector_to_dict(c) for c in page.connectors],
        "text_spans": [text_span_to_dict(t) for t in page.text_spans],
        "images": page.images,
        "metadata": page.metadata,
    }


def page_from_dict(data: dict[str, Any]) -> PageModel:
    return PageModel(
        index=int(data.get("index", 1)),
        width=int(data.get("width", 0)),
        height=int(data.get("height", 0)),
        source_kind=data.get("source_kind", "unknown"),
        title=data.get("title"),
        nodes=[node_from_dict(n) for n in data.get("nodes", [])],
        connectors=[connector_from_dict(c) for c in data.get("connectors", [])],
        text_spans=[text_span_from_dict(t) for t in data.get("text_spans", [])],
        images=data.get("images", []) or [],
        metadata=data.get("metadata", {}) or {},
    )


def bbox_from_list(items: Iterable[float]) -> BBox:
    x1, y1, x2, y2 = [float(v) for v in items]
    return BBox(x1, y1, x2, y2)


def node_to_dict(node: Node) -> dict[str, Any]:
    data = asdict(node)
    data["bbox"] = node.bbox.to_list()
    return data


def node_from_dict(data: dict[str, Any]) -> Node:
    return Node(
        id=data.get("id", ""),
        role=data.get("role", "node"),
        bbox=bbox_from_list(data.get("bbox", [0, 0, 0, 0])),
        text=data.get("text", ""),
        fill=data.get("fill", "#ffffff"),
        stroke=data.get("stroke", "#000000"),
        stroke_width=float(data.get("stroke_width", 2.0)),
        radius=float(data.get("radius", 12.0)),
        text_color=data.get("text_color", "#111111"),
        font_size=float(data.get("font_size", 18.0)),
        align=data.get("align", "center"),
        meta=data.get("meta", {}) or {},
    )


def connector_to_dict(conn: Connector) -> dict[str, Any]:
    data = asdict(conn)
    return data


def connector_from_dict(data: dict[str, Any]) -> Connector:
    return Connector(
        id=data.get("id", ""),
        points=[[float(v) for v in pt] for pt in data.get("points", [])],
        kind=data.get("kind", "arrow"),
        stroke=data.get("stroke", "#222222"),
        stroke_width=float(data.get("stroke_width", 2.0)),
        dashed=bool(data.get("dashed", False)),
        arrow_end=bool(data.get("arrow_end", True)),
        meta=data.get("meta", {}) or {},
    )


def text_span_to_dict(span: TextSpan) -> dict[str, Any]:
    data = asdict(span)
    data["bbox"] = span.bbox.to_list()
    return data


def text_span_from_dict(data: dict[str, Any]) -> TextSpan:
    return TextSpan(
        text=data.get("text", ""),
        bbox=bbox_from_list(data.get("bbox", [0, 0, 0, 0])),
        font_size=data.get("font_size"),
        confidence=data.get("confidence"),
    )


def save_json(path: Path, data: Any) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def is_image_file(path: Path) -> bool:
    return path.suffix.lower() in {".png", ".jpg", ".jpeg", ".bmp", ".gif", ".tif", ".tiff", ".webp"}


def is_pptx_file(path: Path) -> bool:
    return path.suffix.lower() == ".pptx"


def is_docx_file(path: Path) -> bool:
    return path.suffix.lower() == ".docx"


def color_to_rgb(value: str | tuple[int, int, int] | None) -> tuple[int, int, int]:
    if value is None:
        return (255, 255, 255)
    if isinstance(value, tuple):
        return value
    return ImageColor.getrgb(value)


def rgb_to_hex(rgb: tuple[int, int, int]) -> str:
    return "#%02x%02x%02x" % tuple(int(max(0, min(255, v))) for v in rgb)


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def median_rgb(arr: np.ndarray) -> tuple[int, int, int]:
    if arr.size == 0:
        return (255, 255, 255)
    med = np.median(arr.reshape(-1, arr.shape[-1]), axis=0)
    return tuple(int(round(x)) for x in med[:3])


def percentile_rgb(arr: np.ndarray, q: float) -> tuple[int, int, int]:
    if arr.size == 0:
        return (255, 255, 255)
    val = np.percentile(arr.reshape(-1, arr.shape[-1]), q, axis=0)
    return tuple(int(round(x)) for x in val[:3])


def sample_fill_color(crop: Image.Image, bg: tuple[int, int, int]) -> tuple[int, int, int]:
    arr = image_to_np(crop)
    bg_arr = np.array(bg, dtype=np.int32)
    diff = np.sqrt(((arr.astype(np.int32) - bg_arr) ** 2).sum(axis=2))
    gray = (0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]).astype(np.float32)
    mask = (diff > 18) & (gray < 245)
    if mask.sum() < 20:
        h, w = arr.shape[:2]
        cy1 = max(0, h // 4)
        cy2 = min(h, 3 * h // 4)
        cx1 = max(0, w // 4)
        cx2 = min(w, 3 * w // 4)
        sample = arr[cy1:cy2, cx1:cx2, :]
        if sample.size == 0:
            return (255, 255, 255)
        return median_rgb(sample)
    return median_rgb(arr[mask])


class OCRBackend:
    name = "none"

    def extract(self, image: Image.Image) -> list[TextSpan]:
        return []


class NullOCRBackend(OCRBackend):
    name = "none"


class TesseractOCRBackend(OCRBackend):
    name = "tesseract"

    def __init__(self, lang: str = "por+eng"):
        self.lang = lang
        self._module = None
        try:
            import pytesseract  # type: ignore

            self._module = pytesseract
        except Exception:
            self._module = None
        self._exe = shutil.which("tesseract")

    def extract(self, image: Image.Image) -> list[TextSpan]:
        if self._module is not None:
            data = self._module.image_to_data(image, lang=self.lang, output_type=self._module.Output.DICT)
            results: list[TextSpan] = []
            n = len(data.get("text", []))
            for i in range(n):
                txt = str(data["text"][i]).strip()
                if not txt:
                    continue
                conf_raw = data.get("conf", ["-1"])[i]
                try:
                    conf = float(conf_raw)
                except Exception:
                    conf = None
                x = float(data["left"][i])
                y = float(data["top"][i])
                w = float(data["width"][i])
                h = float(data["height"][i])
                results.append(TextSpan(txt, BBox(x, y, x + w, y + h), confidence=conf))
            return results
        if self._exe is None:
            return []
        with tempfile.TemporaryDirectory() as td:
            img_path = Path(td) / "ocr.png"
            image.save(img_path)
            out_base = Path(td) / "ocr_out"
            cmd = [self._exe, str(img_path), str(out_base), "-l", self.lang, "tsv"]
            subprocess.run(cmd, check=False, capture_output=True)
            tsv = out_base.with_suffix(".tsv")
            if not tsv.exists():
                return []
            lines = tsv.read_text(encoding="utf-8", errors="ignore").splitlines()
            header = []
            results = []
            for idx, line in enumerate(lines):
                parts = line.split("\t")
                if idx == 0:
                    header = parts
                    continue
                if len(parts) < 12:
                    continue
                row = dict(zip(header, parts))
                txt = row.get("text", "").strip()
                if not txt:
                    continue
                try:
                    conf = float(row.get("conf", "-1"))
                except Exception:
                    conf = None
                x = float(row.get("left", 0))
                y = float(row.get("top", 0))
                w = float(row.get("width", 0))
                h = float(row.get("height", 0))
                results.append(TextSpan(txt, BBox(x, y, x + w, y + h), confidence=conf))
            return results


def select_ocr_backend(name: str | None) -> OCRBackend:
    if name in (None, "", "auto"):
        backend = TesseractOCRBackend()
        if backend._module is not None or backend._exe is not None:
            return backend
        return NullOCRBackend()
    if name == "none":
        return NullOCRBackend()
    if name == "tesseract":
        return TesseractOCRBackend()
    raise ValueError(f"OCR backend desconhecido: {name}")


def load_image(path: Path) -> Image.Image:
    return Image.open(path).convert("RGB")


def image_to_np(image: Image.Image) -> np.ndarray:
    return np.asarray(image.convert("RGB"), dtype=np.uint8)


def resize_for_analysis(image: Image.Image, scale: float = DEFAULT_SCALE) -> Image.Image:
    if scale <= 0 or scale >= 1:
        return image.copy()
    w, h = image.size
    new_size = (max(1, int(round(w * scale))), max(1, int(round(h * scale))))
    return image.resize(new_size, Image.Resampling.BOX)


def binary_dilate(mask: np.ndarray, iterations: int = 1, kernel_size: int = 3) -> np.ndarray:
    result = mask.copy()
    pad = kernel_size // 2
    for _ in range(iterations):
        padded = np.pad(result, pad, mode="constant", constant_values=False)
        out = np.zeros_like(result, dtype=bool)
        for dy in range(kernel_size):
            for dx in range(kernel_size):
                out |= padded[dy : dy + result.shape[0], dx : dx + result.shape[1]]
        result = out
    return result


def binary_erode(mask: np.ndarray, iterations: int = 1, kernel_size: int = 3) -> np.ndarray:
    result = mask.copy()
    pad = kernel_size // 2
    for _ in range(iterations):
        padded = np.pad(result, pad, mode="constant", constant_values=False)
        out = np.ones_like(result, dtype=bool)
        for dy in range(kernel_size):
            for dx in range(kernel_size):
                out &= padded[dy : dy + result.shape[0], dx : dx + result.shape[1]]
        result = out
    return result


def binary_open(mask: np.ndarray, iterations: int = 1, kernel_size: int = 3) -> np.ndarray:
    return binary_dilate(binary_erode(mask, iterations=iterations, kernel_size=kernel_size), iterations=iterations, kernel_size=kernel_size)


def connected_components(mask: np.ndarray, min_pixels: int = 1) -> list[np.ndarray]:
    h, w = mask.shape
    visited = np.zeros_like(mask, dtype=bool)
    components: list[np.ndarray] = []
    ys, xs = np.where(mask)
    for start_y, start_x in zip(ys.tolist(), xs.tolist()):
        if visited[start_y, start_x]:
            continue
        q: deque[tuple[int, int]] = deque([(start_y, start_x)])
        visited[start_y, start_x] = True
        coords: list[tuple[int, int]] = []
        while q:
            y, x = q.popleft()
            coords.append((y, x))
            y0 = max(0, y - 1)
            y1 = min(h, y + 2)
            x0 = max(0, x - 1)
            x1 = min(w, x + 2)
            for ny in range(y0, y1):
                row = mask[ny]
                vis = visited[ny]
                for nx in range(x0, x1):
                    if row[nx] and not vis[nx]:
                        vis[nx] = True
                        q.append((ny, nx))
        if len(coords) >= min_pixels:
            components.append(np.asarray(coords, dtype=np.int32))
    return components


def component_bbox(component: np.ndarray) -> BBox:
    ys = component[:, 0]
    xs = component[:, 1]
    return BBox(float(xs.min()), float(ys.min()), float(xs.max() + 1), float(ys.max() + 1))


def mask_from_rgb(rgb: np.ndarray) -> tuple[np.ndarray, tuple[int, int, int]]:
    h, w, _ = rgb.shape
    border = np.concatenate(
        [
            rgb[0:4, :, :].reshape(-1, 3),
            rgb[-4:, :, :].reshape(-1, 3),
            rgb[:, 0:4, :].reshape(-1, 3),
            rgb[:, -4:, :].reshape(-1, 3),
        ],
        axis=0,
    )
    bg = median_rgb(border)
    diff_arr = rgb.astype(np.int32) - np.array(bg, dtype=np.int32)
    diff = np.sqrt((diff_arr * diff_arr).sum(axis=2))
    fg = diff > 22
    return fg, bg


def dark_mask_from_rgb(rgb: np.ndarray) -> np.ndarray:
    gray = (0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]).astype(np.float32)
    return gray < 115.0


def runs_in_row(row: np.ndarray, min_len: int) -> list[tuple[int, int]]:
    runs: list[tuple[int, int]] = []
    start = None
    for i, val in enumerate(row.tolist()):
        if val and start is None:
            start = i
        elif not val and start is not None:
            if i - start >= min_len:
                runs.append((start, i))
            start = None
    if start is not None and len(row) - start >= min_len:
        runs.append((start, len(row)))
    return runs


def runs_in_col(col: np.ndarray, min_len: int) -> list[tuple[int, int]]:
    return runs_in_row(col, min_len)


def merge_segments_by_axis(
    candidates: list[tuple[int, int, int]],
    axis: str,
    tol: int = 2,
    min_length: int = 20,
) -> list[dict[str, Any]]:
    if not candidates:
        return []
    candidates = sorted(candidates, key=lambda x: (x[2], x[0], x[1]))
    segments: list[dict[str, Any]] = []
    cur = [*candidates[0]]
    for start, end, pos in candidates[1:]:
        if axis == "h":
            same_band = abs(pos - cur[2]) <= tol and start <= cur[1] + tol and end >= cur[0] - tol
            if same_band:
                cur[0] = min(cur[0], start)
                cur[1] = max(cur[1], end)
                cur[2] = int(round((cur[2] + pos) / 2))
                continue
        else:
            same_band = abs(pos - cur[2]) <= tol and start <= cur[1] + tol and end >= cur[0] - tol
            if same_band:
                cur[0] = min(cur[0], start)
                cur[1] = max(cur[1], end)
                cur[2] = int(round((cur[2] + pos) / 2))
                continue
        if cur[1] - cur[0] >= min_length:
            segments.append({"start": cur[0], "end": cur[1], "pos": cur[2], "axis": axis})
        cur = [start, end, pos]
    if cur[1] - cur[0] >= min_length:
        segments.append({"start": cur[0], "end": cur[1], "pos": cur[2], "axis": axis})
    return segments


def detect_line_segments(dark_mask: np.ndarray, min_len: int = DEFAULT_MIN_LINE_LEN) -> list[dict[str, Any]]:
    h, w = dark_mask.shape
    horizontal_candidates: list[tuple[int, int, int]] = []
    for y in range(h):
        for x1, x2 in runs_in_row(dark_mask[y], min_len):
            horizontal_candidates.append((x1, x2, y))
    vertical_candidates: list[tuple[int, int, int]] = []
    for x in range(w):
        col = dark_mask[:, x]
        for y1, y2 in runs_in_col(col, min_len):
            vertical_candidates.append((y1, y2, x))
    h_segments = merge_segments_by_axis(horizontal_candidates, "h", tol=2, min_length=min_len)
    v_segments = merge_segments_by_axis(vertical_candidates, "v", tol=2, min_length=min_len)
    segments = []
    for idx, seg in enumerate(h_segments, 1):
        segments.append(
            {
                "id": f"seg_h_{idx}",
                "orientation": "h",
                "bbox": [float(seg["start"]), float(seg["pos"] - 1), float(seg["end"]), float(seg["pos"] + 1)],
                "points": [[float(seg["start"]), float(seg["pos"])], [float(seg["end"]), float(seg["pos"])]],
            }
        )
    for idx, seg in enumerate(v_segments, 1):
        segments.append(
            {
                "id": f"seg_v_{idx}",
                "orientation": "v",
                "bbox": [float(seg["pos"] - 1), float(seg["start"]), float(seg["pos"] + 1), float(seg["end"])],
                "points": [[float(seg["pos"]), float(seg["start"])], [float(seg["pos"]), float(seg["end"])]],
            }
        )
    return segments


def infer_role(text: str, bbox: BBox, page_w: int, page_h: int) -> str:
    txt = " ".join(text.split()).strip()
    upper = txt.upper()
    if not txt:
        if bbox.y1 < page_h * 0.16 and bbox.width > page_w * 0.16 and bbox.height < page_h * 0.10:
            return "phase"
        if bbox.x1 < page_w * 0.09 and bbox.height > bbox.width * 1.6:
            return "lane"
        if bbox.width > page_w * 0.55 and bbox.height < page_h * 0.12:
            return "title_band"
        return "node"
    if bbox.y1 < page_h * 0.08 and bbox.width > page_w * 0.45:
        return "title"
    if upper.startswith("FASE") or "FASE" in upper:
        return "phase"
    if bbox.x1 < page_w * 0.08 and bbox.height > bbox.width * 1.3:
        return "lane"
    if "SIM" == upper or "NÃO" == upper or "NAO" == upper or "?" in txt:
        return "decision"
    if "NOTA" in upper or "OBS" in upper:
        return "note"
    if bbox.width > page_w * 0.28 and bbox.height < page_h * 0.18:
        return "section"
    return "node"


def pick_box_style(role: str, interior_rgb: tuple[int, int, int], text_color: tuple[int, int, int] = (17, 17, 17)) -> tuple[str, str, float, float]:
    palette = {
        "title": ("#ffffff", "#ffffff", 0.0, 0.0),
        "title_band": ("#ffffff", "#ffffff", 0.0, 0.0),
        "phase": ("#f3f6ff", "#5c63ff", 2.0, 14.0),
        "lane": ("#222222", "#111111", 0.0, 0.0),
        "decision": ("#d9c5f2", "#7b4bd7", 2.0, 14.0),
        "note": ("#f1f3f4", "#a6a6a6", 1.5, 8.0),
        "section": ("#eefdfd", "#14a1b8", 2.0, 14.0),
        "node": ("#ffffff", "#4a5568", 1.8, 12.0),
    }
    fill, stroke, stroke_width, radius = palette.get(role, palette["node"])
    if role not in {"lane", "title", "title_band"}:
        # Use the sampled interior color if the box looks filled.
        if max(interior_rgb) - min(interior_rgb) > 14 and sum(interior_rgb) < 740:
            fill = rgb_to_hex(interior_rgb)
    return fill, stroke, stroke_width, radius


def crop_with_padding(image: Image.Image, bbox: BBox, pad: int = 8) -> Image.Image:
    w, h = image.size
    bb = bbox.expand(pad, w, h)
    return image.crop((int(bb.x1), int(bb.y1), int(bb.x2), int(bb.y2)))


def ocr_crop(ocr: OCRBackend, image: Image.Image, bbox: BBox) -> list[TextSpan]:
    crop = crop_with_padding(image, bbox, pad=12)
    if crop.width == 0 or crop.height == 0:
        return []
    spans = ocr.extract(crop)
    out: list[TextSpan] = []
    for span in spans:
        shifted = TextSpan(
            text=span.text,
            bbox=BBox(
                span.bbox.x1 + max(0.0, bbox.x1 - 12),
                span.bbox.y1 + max(0.0, bbox.y1 - 12),
                span.bbox.x2 + max(0.0, bbox.x1 - 12),
                span.bbox.y2 + max(0.0, bbox.y1 - 12),
            ),
            font_size=span.font_size,
            confidence=span.confidence,
        )
        out.append(shifted)
    return out


def merge_text_spans(spans: list[TextSpan]) -> str:
    if not spans:
        return ""
    spans = sorted(spans, key=lambda s: (s.bbox.y1, s.bbox.x1))
    lines: list[list[str]] = []
    current: list[TextSpan] = [spans[0]]
    y_band = spans[0].bbox.y1
    for span in spans[1:]:
        if abs(span.bbox.y1 - y_band) <= max(8.0, current[-1].bbox.height * 0.7):
            current.append(span)
            y_band = (y_band + span.bbox.y1) / 2.0
        else:
            lines.append([s.text for s in current])
            current = [span]
            y_band = span.bbox.y1
    lines.append([s.text for s in current])
    cleaned = [" ".join(line).strip() for line in lines]
    return "\n".join([line for line in cleaned if line])


def associate_spans_to_nodes(nodes: list[Node], spans: list[TextSpan]) -> None:
    for node in nodes:
        inside = [span for span in spans if node.bbox.contains(span.bbox, margin=5)]
        if inside and not node.text.strip():
            node.text = merge_text_spans(inside)
        elif inside:
            inside_text = merge_text_spans(inside)
            if inside_text and inside_text not in node.text:
                node.text = inside_text


def detect_boxes_and_nodes(
    image: Image.Image,
    ocr: OCRBackend,
    scale: float = DEFAULT_SCALE,
    box_dilate: int = DEFAULT_BOX_DILATE,
) -> tuple[list[Node], list[TextSpan], dict[str, Any]]:
    rgb = image_to_np(image)
    analysis_scale = max(scale, IMAGE_ANALYSIS_SCALE)
    scaled = resize_for_analysis(image, scale=analysis_scale)
    scaled_rgb = image_to_np(scaled)
    fg_mask, bg = mask_from_rgb(scaled_rgb)
    dark_mask = dark_mask_from_rgb(scaled_rgb)
    filled_mask = fg_mask & ~dark_mask
    core_mask = binary_open(filled_mask, iterations=1, kernel_size=3)
    core_mask = binary_erode(core_mask, iterations=1, kernel_size=3)
    components = connected_components(core_mask, min_pixels=16)
    dark_components = connected_components(dark_mask, min_pixels=20)
    raw_spans: list[TextSpan] = []
    nodes: list[Node] = []
    meta = {"bg_color": rgb_to_hex(bg), "scale": scale, "components": len(components)}
    sw, sh = scaled.size
    ow, oh = image.size
    for idx, comp in enumerate(components, 1):
        bb = component_bbox(comp)
        if bb.width < 8 or bb.height < 6:
            continue
        width = bb.width / analysis_scale
        height = bb.height / analysis_scale
        if width < 26 or height < 12:
            continue
        # Avoid swallowing the whole page when the foreground mask is too dense.
        if width > ow * 0.98 and height > oh * 0.98:
            continue
        role_probe = infer_role("", BBox(0, 0, width, height), ow, oh)
        bbox = BBox(bb.x1 / analysis_scale, bb.y1 / analysis_scale, bb.x2 / analysis_scale, bb.y2 / analysis_scale)
        crop = crop_with_padding(image, bbox, pad=10)
        sampled = sample_fill_color(crop, bg)
        fill, stroke, stroke_width, radius = pick_box_style(role_probe, sampled)
        spans = ocr_crop(ocr, image, bbox)
        txt = merge_text_spans(spans)
        raw_spans.extend(spans)
        # rotate tall narrow text areas for OCR if needed and nothing was extracted
        if not txt and height > width * 1.35:
            rotated = crop.rotate(90, expand=True)
            rot_spans = ocr.extract(rotated)
            if rot_spans:
                txt = merge_text_spans(rot_spans)
        if not txt:
            # use any raw text in the crop if OCR returned lines outside the box.
            txt = ""
        role = infer_role(txt, bbox, ow, oh)
        fill, stroke, stroke_width, radius = pick_box_style(role, sampled)
        font_size = 18.0
        if role in {"title", "title_band"}:
            font_size = 28.0
        elif role == "lane":
            font_size = 14.0
        elif role in {"note", "section"}:
            font_size = 16.0
        node = Node(
            id=f"node_{idx}",
            role=role,
            bbox=bbox,
            text=txt,
            fill=fill,
            stroke=stroke,
            stroke_width=stroke_width,
            radius=radius,
            font_size=font_size,
            text_color="#111111" if role != "lane" else "#ffffff",
            meta={"sampled_fill": rgb_to_hex(sampled)},
        )
        nodes.append(node)
    # Add outline-style boxes or grouped text blocks discovered in the dark mask.
    dark_nodes: list[Node] = []
    dark_idx = 0
    for comp in dark_components:
        bb = component_bbox(comp)
        area = float(len(comp))
        aspect = bb.width / max(1.0, bb.height)
        if bb.width < 18 or bb.height < 12:
            continue
        if area < 120:
            continue
        # Exclude long connector lines.
        if aspect > 8.0 or aspect < 0.15:
            continue
        bbox = BBox(bb.x1 / analysis_scale, bb.y1 / analysis_scale, bb.x2 / analysis_scale, bb.y2 / analysis_scale)
        crop = crop_with_padding(image, bbox, pad=10)
        sampled = sample_fill_color(crop, bg)
        spans = ocr_crop(ocr, image, bbox)
        txt = merge_text_spans(spans)
        role = infer_role(txt, bbox, ow, oh)
        fill, stroke, stroke_width, radius = pick_box_style(role, sampled)
        dark_idx += 1
        dark_nodes.append(
            Node(
                id=f"dark_{dark_idx}",
                role=role,
                bbox=bbox,
                text=txt,
                fill=fill,
                stroke=stroke,
                stroke_width=stroke_width,
                radius=radius,
                font_size=18.0 if role not in {"title", "title_band"} else 28.0,
                text_color="#111111" if role != "lane" else "#ffffff",
                meta={"sampled_fill": rgb_to_hex(sampled)},
            )
        )
    nodes.extend(dark_nodes)
    # Deduplicate nested nodes: keep larger outer node, remove tiny boxes contained in it.
    pruned: list[Node] = []
    for node in sorted(nodes, key=lambda n: (n.bbox.width * n.bbox.height), reverse=True):
        if any(other is not node and other.bbox.contains(node.bbox, margin=4) and (other.bbox.width * other.bbox.height) > (node.bbox.width * node.bbox.height) * 1.5 for other in pruned):
            continue
        pruned.append(node)
    pruned = sorted(pruned, key=lambda n: (n.bbox.y1, n.bbox.x1))
    # Enrich text spans after node pruning.
    associate_spans_to_nodes(pruned, raw_spans)
    return pruned, raw_spans, meta


def detect_connectors(image: Image.Image, nodes: list[Node], min_len: int = DEFAULT_MIN_LINE_LEN) -> list[Connector]:
    rgb = image_to_np(image)
    scaled = resize_for_analysis(image, scale=max(DEFAULT_SCALE, IMAGE_ANALYSIS_SCALE))
    scaled_rgb = image_to_np(scaled)
    dark = dark_mask_from_rgb(scaled_rgb)
    # Reduce text noise by removing very tiny connected components before line detection.
    dark_components = connected_components(dark, min_pixels=6)
    line_candidates: list[tuple[float, float, float, float]] = []
    for comp in dark_components:
        bb = component_bbox(comp)
        if bb.width >= min_len / 2 and bb.height <= 5:
            line_candidates.append((bb.x1, bb.y1, bb.x2, bb.y2))
        elif bb.height >= min_len / 2 and bb.width <= 5:
            line_candidates.append((bb.x1, bb.y1, bb.x2, bb.y2))
    # Additional row/column scan to capture longer connector segments.
    segments = detect_line_segments(dark, min_len=max(10, int(min_len * max(DEFAULT_SCALE, IMAGE_ANALYSIS_SCALE))))
    out: list[Connector] = []
    for idx, seg in enumerate(segments, 1):
        pts = [[float(x / max(DEFAULT_SCALE, IMAGE_ANALYSIS_SCALE)), float(y / max(DEFAULT_SCALE, IMAGE_ANALYSIS_SCALE))] for x, y in seg["points"]]
        bb = bbox_from_list(seg["bbox"])
        bb_scaled = BBox(bb.x1 / max(DEFAULT_SCALE, IMAGE_ANALYSIS_SCALE), bb.y1 / max(DEFAULT_SCALE, IMAGE_ANALYSIS_SCALE), bb.x2 / max(DEFAULT_SCALE, IMAGE_ANALYSIS_SCALE), bb.y2 / max(DEFAULT_SCALE, IMAGE_ANALYSIS_SCALE))
        start_pt = pts[0]
        end_pt = pts[-1]
        # Determine closest node to each endpoint.
        start_node = closest_node_to_point(nodes, tuple(start_pt), max_distance=45.0)
        end_node = closest_node_to_point(nodes, tuple(end_pt), max_distance=45.0)
        is_arrow = start_node is not None and end_node is not None and start_node.id != end_node.id
        if not is_arrow or (bb_scaled.width < 25 and bb_scaled.height < 25):
            continue
        out.append(
            Connector(
                id=seg["id"],
                points=pts,
                kind="arrow" if is_arrow else "line",
                stroke="#202020",
                stroke_width=2.0,
                dashed=False,
                arrow_end=is_arrow,
                meta={"bbox": bb_scaled.to_list()},
            )
        )
    # Remove obviously duplicate connectors based on identical endpoints.
    deduped: list[Connector] = []
    seen = set()
    for conn in out:
        key = tuple(round(v, 1) for pt in conn.points for v in pt)
        if key in seen:
            continue
        seen.add(key)
        deduped.append(conn)
    return deduped


def closest_node_to_point(nodes: list[Node], point: tuple[float, float], max_distance: float = 80.0) -> Node | None:
    px, py = point
    best: Node | None = None
    best_dist = max_distance
    for node in nodes:
        bb = node.bbox
        dx = max(bb.x1 - px, 0.0, px - bb.x2)
        dy = max(bb.y1 - py, 0.0, py - bb.y2)
        dist = math.hypot(dx, dy)
        if dist < best_dist:
            best = node
            best_dist = dist
    return best


def analyze_image_path(path: Path, ocr_backend: OCRBackend, scale: float = DEFAULT_SCALE) -> DocumentModel:
    image = load_image(path)
    nodes, spans, meta = detect_boxes_and_nodes(image, ocr_backend, scale=max(scale, IMAGE_ANALYSIS_SCALE))
    connectors = detect_connectors(image, nodes)
    title = None
    for node in nodes:
        if node.role in {"title", "title_band"} and node.text.strip():
            title = node.text.strip().splitlines()[0][:120]
            break
    page = PageModel(
        index=1,
        width=image.width,
        height=image.height,
        source_kind="image",
        title=title,
        nodes=nodes,
        connectors=connectors,
        text_spans=spans,
        images=[],
        metadata=meta,
    )
    return DocumentModel(
        source_path=str(path),
        source_kind="image",
        created_at=datetime.now(timezone.utc).isoformat(),
        pages=[page],
        metadata={"ocr_backend": ocr_backend.name},
    )


def emu_to_px(value: int) -> float:
    return value / EMU_PER_INCH * DEFAULT_DPI


def px_to_emu(value: float) -> int:
    return int(round(value / DEFAULT_DPI * EMU_PER_INCH))


def parse_pptx_slide_dimensions(presentation_xml: bytes) -> tuple[int, int]:
    root = etree.fromstring(presentation_xml)
    sld_sz = root.find(".//p:sldSz", namespaces=NS_PPT)
    if sld_sz is None:
        return (1280, 720)
    cx = int(sld_sz.get("cx", "12192000"))
    cy = int(sld_sz.get("cy", "6858000"))
    return (int(round(emu_to_px(cx))), int(round(emu_to_px(cy))))


def rels_map_from_xml(rels_xml: bytes) -> dict[str, str]:
    root = etree.fromstring(rels_xml)
    out = {}
    for rel in root.findall("{http://schemas.openxmlformats.org/package/2006/relationships}Relationship"):
        out[rel.get("Id")] = rel.get("Target")
    return out


def resolve_zip_target(base: str, target: str) -> str:
    base_path = Path(base)
    resolved = (base_path.parent / target).as_posix()
    return str(Path(resolved).as_posix())


def get_xml_text(node: etree._Element) -> str:
    parts: list[str] = []
    for t in node.findall(".//a:t", namespaces=NS_PPT):
        if t.text:
            parts.append(t.text)
    for t in node.findall(".//w:t", namespaces=NS_W):
        if t.text:
            parts.append(t.text)
    return "\n".join([p for p in parts if p.strip()]).strip()


def pptx_shape_bbox(shape: etree._Element) -> BBox | None:
    xfrm = shape.find(".//a:xfrm", namespaces=NS_PPT)
    if xfrm is None:
        return None
    off = xfrm.find(".//a:off", namespaces=NS_PPT)
    ext = xfrm.find(".//a:ext", namespaces=NS_PPT)
    if off is None or ext is None:
        return None
    x = emu_to_px(int(off.get("x", "0")))
    y = emu_to_px(int(off.get("y", "0")))
    w = emu_to_px(int(ext.get("cx", "0")))
    h = emu_to_px(int(ext.get("cy", "0")))
    return BBox(x, y, x + w, y + h)


def pptx_slide_images(zipf: zipfile.ZipFile, slide_path: str, rels: dict[str, str]) -> list[dict[str, Any]]:
    root = etree.fromstring(zipf.read(slide_path))
    images: list[dict[str, Any]] = []
    for pic in root.findall(".//p:pic", namespaces=NS_PPT):
        blip = pic.find(".//a:blip", namespaces=NS_PPT)
        if blip is None:
            continue
        rid = blip.get(f"{{{NS_PPT['r']}}}embed")
        if not rid or rid not in rels:
            continue
        target = resolve_zip_target(slide_path, rels[rid])
        path = target.replace("\\", "/")
        bbox = pptx_shape_bbox(pic)
        images.append(
            {
                "rid": rid,
                "path": path,
                "name": pic.find(".//p:cNvPr", namespaces=NS_PPT).get("name") if pic.find(".//p:cNvPr", namespaces=NS_PPT) is not None else "image",
                "bbox": bbox.to_list() if bbox else None,
            }
        )
    return images


def pptx_slide_shapes(zipf: zipfile.ZipFile, slide_path: str, rels: dict[str, str]) -> list[dict[str, Any]]:
    root = etree.fromstring(zipf.read(slide_path))
    shapes: list[dict[str, Any]] = []
    for shape in root.findall(".//p:sp", namespaces=NS_PPT):
        bbox = pptx_shape_bbox(shape)
        txt = get_xml_text(shape)
        name_el = shape.find(".//p:cNvPr", namespaces=NS_PPT)
        shapes.append(
            {
                "kind": "text",
                "name": name_el.get("name") if name_el is not None else "",
                "id": name_el.get("id") if name_el is not None else None,
                "text": txt,
                "bbox": bbox.to_list() if bbox else None,
            }
        )
    for conn in root.findall(".//p:cxnSp", namespaces=NS_PPT):
        bbox = pptx_shape_bbox(conn)
        name_el = conn.find(".//p:cNvPr", namespaces=NS_PPT)
        shapes.append(
            {
                "kind": "connector",
                "name": name_el.get("name") if name_el is not None else "",
                "id": name_el.get("id") if name_el is not None else None,
                "text": get_xml_text(conn),
                "bbox": bbox.to_list() if bbox else None,
            }
        )
    return shapes


def should_treat_slide_as_image(images: list[dict[str, Any]], slide_w: int, slide_h: int) -> bool:
    if not images:
        return False
    if len(images) == 1:
        bbox = images[0].get("bbox")
        if bbox:
            bb = bbox_from_list(bbox)
            coverage = (bb.width * bb.height) / max(1.0, slide_w * slide_h)
            if coverage >= 0.55:
                return True
    return len(images) >= 1 and slide_w * slide_h > 0 and len(images) <= 3


def analyze_pptx_path(path: Path, ocr_backend: OCRBackend, scale: float = DEFAULT_SCALE) -> DocumentModel:
    pages: list[PageModel] = []
    with zipfile.ZipFile(path) as z:
        presentation_xml = z.read("ppt/presentation.xml")
        slide_w, slide_h = parse_pptx_slide_dimensions(presentation_xml)
        pres_root = etree.fromstring(presentation_xml)
        slide_ids = [
            rel.get(f"{{{NS_PPT['r']}}}id")
            for rel in pres_root.findall(".//p:sldId", namespaces=NS_PPT)
        ]
        pres_rels = rels_map_from_xml(z.read("ppt/_rels/presentation.xml.rels"))
        slide_paths = []
        for rid in slide_ids:
            target = pres_rels.get(rid)
            if not target:
                continue
            slide_paths.append("ppt/" + target.replace("../", ""))
        for idx, slide_path in enumerate(slide_paths, 1):
            rels_path = str(Path(slide_path).with_name("_rels") / (Path(slide_path).name + ".rels")).replace("\\", "/")
            slide_rels = rels_map_from_xml(z.read(rels_path))
            imgs = pptx_slide_images(z, slide_path, slide_rels)
            shapes = pptx_slide_shapes(z, slide_path, slide_rels)
            title = None
            nodes: list[Node] = []
            spans: list[TextSpan] = []
            connectors: list[Connector] = []
            if should_treat_slide_as_image(imgs, slide_w, slide_h):
                # If the slide is image-heavy, prefer the embedded image and analyze it like a screenshot.
                chosen = max(imgs, key=lambda item: (bbox_from_list(item["bbox"]).width * bbox_from_list(item["bbox"]).height) if item.get("bbox") else 0)
                target = chosen["path"]
                if target in z.namelist():
                    with z.open(target) as fh:
                        with Image.open(fh) as im:
                            img = im.convert("RGB")
                            temp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
                            temp.close()
                            img.save(temp.name)
                            analyzed = analyze_image_path(Path(temp.name), ocr_backend, scale=scale)
                            os.unlink(temp.name)
                            page = analyzed.pages[0]
                            page.index = idx
                            page.width = slide_w
                            page.height = slide_h
                            page.source_kind = "pptx-image"
                            page.images = imgs
                            page.metadata.update({"slide_path": slide_path, "pptx_shapes": shapes})
                            pages.append(page)
                            continue
            # Otherwise, build a shape-based page.
            for s in shapes:
                bbox = bbox_from_list(s["bbox"]) if s.get("bbox") else BBox(0, 0, 0, 0)
                if s["kind"] == "text":
                    txt = s.get("text", "")
                    if not txt.strip():
                        continue
                    role = infer_role(txt, bbox, slide_w, slide_h)
                    fill, stroke, stroke_width, radius = pick_box_style(role, (245, 245, 245))
                    node = Node(
                        id=f"slide{idx}_{s.get('id','sp')}",
                        role=role,
                        bbox=bbox,
                        text=txt,
                        fill=fill,
                        stroke=stroke,
                        stroke_width=stroke_width,
                        radius=radius,
                        font_size=18.0 if role not in {"title", "title_band"} else 28.0,
                    )
                    nodes.append(node)
                    if role in {"title", "title_band"} and not title:
                        title = txt.splitlines()[0][:120]
                elif s["kind"] == "connector":
                    if bbox.width > 0 and bbox.height > 0:
                        connectors.append(
                            Connector(
                                id=f"slide{idx}_{s.get('id','cxn')}",
                                points=[[bbox.x1, bbox.y1], [bbox.x2, bbox.y2]],
                                kind="line",
                                stroke="#222222",
                                stroke_width=2.0,
                                arrow_end=True,
                                meta=s,
                            )
                        )
            # If images are present but not analyzed, still keep them for export.
            page = PageModel(
                index=idx,
                width=slide_w,
                height=slide_h,
                source_kind="pptx",
                title=title,
                nodes=nodes,
                connectors=connectors,
                text_spans=spans,
                images=imgs,
                metadata={"slide_path": slide_path, "pptx_shapes": shapes},
            )
            pages.append(page)
    return DocumentModel(
        source_path=str(path),
        source_kind="pptx",
        created_at=datetime.now(timezone.utc).isoformat(),
        pages=pages,
        metadata={"ocr_backend": ocr_backend.name},
    )


def docx_paragraph_text(paragraphs: list[Any]) -> list[str]:
    out: list[str] = []
    for p in paragraphs:
        txt = getattr(p, "text", "").strip()
        if txt:
            out.append(txt)
    return out


def analyze_docx_path(path: Path, ocr_backend: OCRBackend, scale: float = DEFAULT_SCALE) -> DocumentModel:
    from docx import Document  # type: ignore

    doc = Document(str(path))
    paragraphs = docx_paragraph_text(doc.paragraphs)
    table_lines: list[str] = []
    for table in doc.tables:
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells]
            table_lines.append(" | ".join(cells))
    page_text = paragraphs + table_lines
    nodes: list[Node] = []
    y = 80.0
    width = 1100.0
    title = paragraphs[0] if paragraphs else None
    for idx, text in enumerate(page_text, 1):
        lines = text.splitlines() or [text]
        h = 40.0 + 18.0 * max(0, len(lines) - 1)
        bbox = BBox(60.0, y, width, y + h)
        role = "title" if idx == 1 else "node"
        if idx > 1 and (len(text) < 90 or "|" in text):
            role = "note"
        nodes.append(
            Node(
                id=f"docx_{idx}",
                role=role,
                bbox=bbox,
                text=text,
                fill="#ffffff" if role != "title" else "#f2f2f2",
                stroke="#999999",
                stroke_width=1.2,
                radius=6.0,
                font_size=18.0 if role != "title" else 24.0,
                align="left",
            )
        )
        y += h + 14.0
    page = PageModel(
        index=1,
        width=1280,
        height=max(900, int(y + 120)),
        source_kind="docx",
        title=title,
        nodes=nodes,
        connectors=[],
        text_spans=[],
        images=[],
        metadata={"paragraph_count": len(paragraphs), "table_lines": len(table_lines)},
    )
    return DocumentModel(
        source_path=str(path),
        source_kind="docx",
        created_at=datetime.now(timezone.utc).isoformat(),
        pages=[page],
        metadata={"ocr_backend": ocr_backend.name},
    )


def analyze_path(path: Path, ocr_backend: OCRBackend, scale: float = DEFAULT_SCALE) -> DocumentModel:
    if is_image_file(path):
        return analyze_image_path(path, ocr_backend, scale=scale)
    if is_pptx_file(path):
        return analyze_pptx_path(path, ocr_backend, scale=scale)
    if is_docx_file(path):
        return analyze_docx_path(path, ocr_backend, scale=scale)
    raise ValueError(f"Tipo de arquivo não suportado: {path.suffix}")


def try_load_font(size: int) -> ImageFont.ImageFont:
    for candidate in [
        "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/seguiemj.ttf",
        "C:/Windows/Fonts/segoeui.ttf",
    ]:
        if Path(candidate).exists():
            try:
                return ImageFont.truetype(candidate, size=size)
            except Exception:
                pass
    return ImageFont.load_default()


def wrap_text(text: str, font: ImageFont.ImageFont, max_width: int) -> list[str]:
    if not text:
        return [""]
    lines: list[str] = []
    for block in text.splitlines():
        words = block.split()
        if not words:
            lines.append("")
            continue
        cur = words[0]
        for word in words[1:]:
            trial = cur + " " + word
            bbox = font.getbbox(trial)
            if bbox[2] - bbox[0] <= max_width:
                cur = trial
            else:
                lines.append(cur)
                cur = word
        lines.append(cur)
    return lines


def render_page_pil(page: PageModel, background: str = "#ffffff") -> Image.Image:
    img = Image.new("RGB", (page.width, page.height), background)
    draw = ImageDraw.Draw(img)
    for conn in page.connectors:
        pts = [tuple(pt) for pt in conn.points]
        if len(pts) >= 2:
            if conn.dashed:
                for i in range(len(pts) - 1):
                    draw.line(pts[i] + pts[i + 1], fill=conn.stroke, width=int(conn.stroke_width), joint="curve")
            else:
                draw.line(pts, fill=conn.stroke, width=int(conn.stroke_width))
            if conn.arrow_end and len(pts) >= 2:
                draw_arrow_head(draw, pts[-2], pts[-1], fill=conn.stroke)
    for node in page.nodes:
        draw_node_pil(draw, node)
    for span in page.text_spans:
        font = try_load_font(14)
        draw.text((span.bbox.x1, span.bbox.y1), span.text, fill="#444444", font=font)
    return img


def draw_arrow_head(draw: ImageDraw.ImageDraw, start: tuple[float, float], end: tuple[float, float], fill: str = "#222222") -> None:
    sx, sy = start
    ex, ey = end
    dx = ex - sx
    dy = ey - sy
    angle = math.atan2(dy, dx)
    size = 10.0
    p1 = (ex, ey)
    p2 = (ex - size * math.cos(angle - math.pi / 6), ey - size * math.sin(angle - math.pi / 6))
    p3 = (ex - size * math.cos(angle + math.pi / 6), ey - size * math.sin(angle + math.pi / 6))
    draw.polygon([p1, p2, p3], fill=fill)


def draw_node_pil(draw: ImageDraw.ImageDraw, node: Node) -> None:
    bb = node.bbox
    if node.role in {"lane"}:
        draw.rounded_rectangle([bb.x1, bb.y1, bb.x2, bb.y2], radius=max(0, node.radius), fill=node.fill, outline=node.stroke, width=int(max(1, node.stroke_width)))
        font = try_load_font(int(node.font_size))
        lines = wrap_text(node.text, font, int(bb.width - 18))
        total_h = len(lines) * (font.size + 2)
        y = bb.cy - total_h / 2
        for line in lines:
            bbox = font.getbbox(line)
            x = bb.cx - (bbox[2] - bbox[0]) / 2
            draw.text((x, y), line, font=font, fill=node.text_color)
            y += font.size + 2
        return
    if node.role == "title" or node.role == "title_band":
        font = try_load_font(int(node.font_size))
        lines = wrap_text(node.text, font, int(bb.width - 20))
        y = bb.y1 + 4
        for line in lines:
            draw.text((bb.x1, y), line, font=font, fill=node.text_color)
            y += font.size + 4
        return
    draw.rounded_rectangle([bb.x1, bb.y1, bb.x2, bb.y2], radius=max(0, node.radius), fill=node.fill, outline=node.stroke, width=int(max(1, node.stroke_width)))
    font = try_load_font(int(node.font_size))
    lines = wrap_text(node.text, font, int(bb.width - 18))
    if node.align == "left":
        y = bb.y1 + 10
        for line in lines:
            draw.text((bb.x1 + 10, y), line, font=font, fill=node.text_color)
            y += font.size + 3
    else:
        total_h = len(lines) * (font.size + 3)
        y = bb.cy - total_h / 2
        for line in lines:
            bbox = font.getbbox(line)
            x = bb.cx - (bbox[2] - bbox[0]) / 2
            draw.text((x, y), line, font=font, fill=node.text_color)
            y += font.size + 3


def render_page_matplotlib(page: PageModel, out_path: Path | None = None) -> Image.Image:
    try:
        import matplotlib.pyplot as plt
        from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
    except Exception:
        return render_page_pil(page)

    dpi = 120
    fig_w = max(6, page.width / dpi)
    fig_h = max(4, page.height / dpi)
    fig, ax = plt.subplots(figsize=(fig_w, fig_h), dpi=dpi)
    ax.set_xlim(0, page.width)
    ax.set_ylim(page.height, 0)
    ax.axis("off")
    ax.set_facecolor("white")
    for conn in page.connectors:
        pts = conn.points
        if len(pts) < 2:
            continue
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        if conn.dashed:
            ax.plot(xs, ys, color=conn.stroke, linewidth=conn.stroke_width, linestyle=(0, (4, 3)))
        else:
            ax.plot(xs, ys, color=conn.stroke, linewidth=conn.stroke_width)
        if conn.arrow_end:
            p0 = pts[-2]
            p1 = pts[-1]
            arrow = FancyArrowPatch(
                (p0[0], p0[1]),
                (p1[0], p1[1]),
                arrowstyle="-|>",
                mutation_scale=12,
                linewidth=0,
                color=conn.stroke,
            )
            ax.add_patch(arrow)
    for node in page.nodes:
        bb = node.bbox
        patch = FancyBboxPatch(
            (bb.x1, bb.y1),
            bb.width,
            bb.height,
            boxstyle=f"round,pad=0.02,rounding_size={node.radius}",
            linewidth=node.stroke_width,
            edgecolor=node.stroke,
            facecolor=node.fill,
        )
        if node.role in {"title", "title_band"}:
            patch.set_facecolor("none")
            patch.set_edgecolor("none")
        ax.add_patch(patch)
        if node.text.strip():
            font_size = node.font_size
            if node.role in {"title", "title_band"}:
                font_size = max(font_size, 24.0)
                ax.text(bb.x1, bb.y1 + font_size, node.text, fontsize=font_size, ha="left", va="top", color=node.text_color, fontweight="bold")
            else:
                ax.text(
                    bb.cx,
                    bb.cy,
                    node.text,
                    fontsize=font_size,
                    ha="center" if node.align != "left" else "left",
                    va="center",
                    color=node.text_color,
                    wrap=True,
                )
    for span in page.text_spans:
        ax.text(span.bbox.x1, span.bbox.y1, span.text, fontsize=12, ha="left", va="top", color="#555555")
    fig.tight_layout(pad=0)
    if out_path is not None:
        fig.savefig(out_path, dpi=dpi, bbox_inches="tight", pad_inches=0.0, facecolor="white")
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
        tmp_path = Path(tmp.name)
    fig.savefig(tmp_path, dpi=dpi, bbox_inches="tight", pad_inches=0.0, facecolor="white")
    plt.close(fig)
    img = Image.open(tmp_path).convert("RGB")
    try:
        tmp_path.unlink(missing_ok=True)
    except Exception:
        pass
    return img


def render_page(page: PageModel, renderer: str = "auto", out_path: Path | None = None) -> Image.Image:
    if renderer == "pil":
        return render_page_pil(page)
    if renderer == "matplotlib":
        return render_page_matplotlib(page, out_path=out_path)
    # auto
    try:
        return render_page_matplotlib(page, out_path=out_path)
    except Exception:
        return render_page_pil(page)


def svg_escape(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&apos;")
    )


def render_page_svg(page: PageModel) -> str:
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{page.width}" height="{page.height}" viewBox="0 0 {page.width} {page.height}">',
        '<rect x="0" y="0" width="100%" height="100%" fill="#ffffff"/>',
    ]
    for conn in page.connectors:
        if len(conn.points) < 2:
            continue
        pts = " ".join(f"{x},{y}" for x, y in conn.points)
        dash = ' stroke-dasharray="6,4"' if conn.dashed else ""
        parts.append(
            f'<polyline points="{pts}" fill="none" stroke="{conn.stroke}" stroke-width="{conn.stroke_width}"{dash}/>'
        )
    for node in page.nodes:
        bb = node.bbox
        rx = max(0.0, node.radius)
        ry = rx
        fill = "none" if node.role in {"title", "title_band"} else node.fill
        stroke = "none" if node.role in {"title", "title_band"} else node.stroke
        sw = 0 if node.role in {"title", "title_band"} else node.stroke_width
        parts.append(
            f'<rect x="{bb.x1}" y="{bb.y1}" width="{bb.width}" height="{bb.height}" rx="{rx}" ry="{ry}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'
        )
        if node.text.strip():
            text_x = bb.x1 + 10 if node.align == "left" else bb.cx
            anchor = "start" if node.align == "left" else "middle"
            if node.role in {"title", "title_band"}:
                parts.append(
                    f'<text x="{text_x}" y="{bb.y1 + node.font_size}" font-family="Arial, sans-serif" font-size="{max(node.font_size, 24.0)}" font-weight="bold" fill="{node.text_color}" text-anchor="{anchor}">{svg_escape(node.text)}</text>'
                )
            else:
                lines = node.text.splitlines() or [node.text]
                line_y = bb.cy - ((len(lines) - 1) * node.font_size * 0.6) / 2
                for line in lines:
                    parts.append(
                        f'<text x="{text_x}" y="{line_y}" font-family="Arial, sans-serif" font-size="{node.font_size}" fill="{node.text_color}" text-anchor="{anchor}">{svg_escape(line)}</text>'
                    )
                    line_y += node.font_size * 1.2
    parts.append("</svg>")
    return "\n".join(parts)


def render_model(model: DocumentModel, out_dir: Path, renderer: str = "auto") -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    out_paths: list[Path] = []
    for page in model.pages:
        img = render_page(page, renderer=renderer)
        png_path = out_dir / f"page_{page.index:03d}.png"
        img.save(png_path)
        svg_path = out_dir / f"page_{page.index:03d}.svg"
        svg_path.write_text(render_page_svg(page), encoding="utf-8")
        out_paths.append(png_path)
    return out_paths


def write_analysis_outputs(model: DocumentModel, out_dir: Path) -> tuple[Path, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / "analysis.json"
    save_json(json_path, model.to_dict())
    render_dir = out_dir / "render"
    render_model(model, render_dir)
    return json_path, render_dir


def ensure_docx_from_model(model: DocumentModel, output_path: Path, rendered_dir: Path | None = None) -> None:
    from docx import Document  # type: ignore
    from docx.shared import Inches, Pt  # type: ignore

    doc = Document()
    sec = doc.sections[0]
    sec.top_margin = Inches(0.5)
    sec.bottom_margin = Inches(0.5)
    sec.left_margin = Inches(0.5)
    sec.right_margin = Inches(0.5)
    title = Path(model.source_path).name
    doc.add_heading(f"DocFlow reconstruction - {title}", 0)
    doc.add_paragraph(f"Source kind: {model.source_kind}")
    doc.add_paragraph(f"Created: {model.created_at}")
    doc.add_paragraph("This DOCX is a visual reconstruction plus structured extraction.")
    for page in model.pages:
        doc.add_heading(f"Page {page.index}", level=1)
        if rendered_dir:
            png_path = rendered_dir / f"page_{page.index:03d}.png"
            if png_path.exists():
                doc.add_picture(str(png_path), width=Inches(7.5))
        if page.title:
            doc.add_paragraph(f"Title: {page.title}")
        for node in page.nodes:
            p = doc.add_paragraph(style="List Bullet")
            p.add_run(f"{node.role}: ").bold = True
            p.add_run(node.text[:250] if node.text else "(empty)")
        for key, value in page.metadata.items():
            doc.add_paragraph(f"{key}: {value}")
    doc.add_page_break()
    doc.add_heading("Structured JSON", level=1)
    for line in json.dumps(model.to_dict(), ensure_ascii=False, indent=2).splitlines():
        p = doc.add_paragraph()
        run = p.add_run(line)
        run.font.name = "Consolas"
        run.font.size = Pt(8)
    doc.save(str(output_path))


def build_pptx_from_images(image_paths: list[Path], output_path: Path, slide_size: tuple[int, int] = (1280, 720)) -> None:
    # Best effort: use python-pptx when available, otherwise write a minimal OOXML package.
    try:
        from pptx import Presentation  # type: ignore
        from pptx.util import Inches  # type: ignore

        prs = Presentation()
        prs.slide_width = px_to_emu(slide_size[0])
        prs.slide_height = px_to_emu(slide_size[1])
        blank_layout = prs.slide_layouts[6]
        for img_path in image_paths:
            slide = prs.slides.add_slide(blank_layout)
            slide.shapes.add_picture(str(img_path), 0, 0, width=prs.slide_width, height=prs.slide_height)
        # Remove default first slide if it exists and is blank.
        if len(prs.slides) > len(image_paths):
            xml_slides = prs.slides._sldIdLst  # type: ignore[attr-defined]
            # Remove the first slide created by Presentation() when present.
            if len(prs.slides) == len(image_paths) + 1:
                rId = xml_slides[0].rId
                prs.part.drop_rel(rId)
                del xml_slides[0]
        prs.save(str(output_path))
        return
    except Exception:
        pass
    build_minimal_pptx_package(image_paths, output_path, slide_size=slide_size)


def build_minimal_pptx_package(image_paths: list[Path], output_path: Path, slide_size: tuple[int, int] = (1280, 720)) -> None:
    # This is a compact, image-backed PPTX package for environments without python-pptx.
    # The deck is intentionally simple: each slide is a full-slide image.
    cx = px_to_emu(slide_size[0])
    cy = px_to_emu(slide_size[1])
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / "_rels").mkdir(parents=True, exist_ok=True)
        (root / "docProps").mkdir(parents=True, exist_ok=True)
        (root / "ppt" / "_rels").mkdir(parents=True, exist_ok=True)
        (root / "ppt" / "slides" / "_rels").mkdir(parents=True, exist_ok=True)
        (root / "ppt" / "slideLayouts" / "_rels").mkdir(parents=True, exist_ok=True)
        (root / "ppt" / "slideMasters" / "_rels").mkdir(parents=True, exist_ok=True)
        (root / "ppt" / "theme").mkdir(parents=True, exist_ok=True)
        (root / "ppt" / "media").mkdir(parents=True, exist_ok=True)

        # Core package files
        (root / "[Content_Types].xml").write_text(
            """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Default Extension="png" ContentType="image/png"/>
  <Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/>
  <Override PartName="/ppt/slides/slide1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>
  <Override PartName="/ppt/slideLayouts/slideLayout1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideLayout+xml"/>
  <Override PartName="/ppt/slideMasters/slideMaster1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideMaster+xml"/>
  <Override PartName="/ppt/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>
  <Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>
  <Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>
</Types>
""",
            encoding="utf-8",
        )
        (root / "_rels" / ".rels").write_text(
            """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="ppt/presentation.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>
  <Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/>
</Relationships>
""",
            encoding="utf-8",
        )
        now = datetime.now(timezone.utc).isoformat()
        (root / "docProps" / "core.xml").write_text(
            f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties"
    xmlns:dc="http://purl.org/dc/elements/1.1/"
    xmlns:dcterms="http://purl.org/dc/terms/"
    xmlns:dcmitype="http://purl.org/dc/dcmitype/"
    xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
  <dc:title>DocFlow Reconstruction</dc:title>
  <dc:creator>Codex</dc:creator>
  <cp:lastModifiedBy>Codex</cp:lastModifiedBy>
  <dcterms:created xsi:type="dcterms:W3CDTF">{now}</dcterms:created>
  <dcterms:modified xsi:type="dcterms:W3CDTF">{now}</dcterms:modified>
</cp:coreProperties>
""",
            encoding="utf-8",
        )
        (root / "docProps" / "app.xml").write_text(
            """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties"
  xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes">
  <Application>Microsoft Office PowerPoint</Application>
  <PresentationFormat>Custom</PresentationFormat>
  <Slides>1</Slides>
  <Notes>0</Notes>
  <HiddenSlides>0</HiddenSlides>
  <MMClips>0</MMClips>
  <ScaleCrop>false</ScaleCrop>
  <HeadingPairs>
    <vt:vector size="2" baseType="variant">
      <vt:variant><vt:lpstr>Slides</vt:lpstr></vt:variant>
      <vt:variant><vt:i4>1</vt:i4></vt:variant>
    </vt:vector>
  </HeadingPairs>
  <TitlesOfParts>
    <vt:vector size="1" baseType="lpstr"><vt:lpstr>Slide 1</vt:lpstr></vt:vector>
  </TitlesOfParts>
</Properties>
""",
            encoding="utf-8",
        )

        (root / "ppt" / "presentation.xml").write_text(
            f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:presentation xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
    xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">
  <p:sldMasterIdLst>
    <p:sldMasterId id="2147483648" r:id="rId1"/>
  </p:sldMasterIdLst>
  <p:sldIdLst>
    {"".join(f'<p:sldId id="{256 + i}" r:id="rId{2 + i}"/>' for i in range(len(image_paths)))}
  </p:sldIdLst>
  <p:sldSz cx="{cx}" cy="{cy}" type="screen4x3"/>
  <p:notesSz cx="6858000" cy="9144000"/>
</p:presentation>
""",
            encoding="utf-8",
        )
        pres_rels = [
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">',
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster" Target="slideMasters/slideMaster1.xml"/>',
        ]
        for i in range(len(image_paths)):
            pres_rels.append(
                f'<Relationship Id="rId{2 + i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide{i + 1}.xml"/>'
            )
        pres_rels.append(
            '<Relationship Id="rId100" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme" Target="theme/theme1.xml"/>'
        )
        pres_rels.append("</Relationships>")
        (root / "ppt" / "_rels" / "presentation.xml.rels").write_text("\n".join(pres_rels), encoding="utf-8")

        (root / "ppt" / "slideMasters" / "slideMaster1.xml").write_text(
            """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:sldMaster xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
    xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">
  <p:cSld>
    <p:spTree>
      <p:nvGrpSpPr>
        <p:cNvPr id="1" name=""/>
        <p:cNvGrpSpPr/>
        <p:nvPr/>
      </p:nvGrpSpPr>
      <p:grpSpPr>
        <a:xfrm>
          <a:off x="0" y="0"/>
          <a:ext cx="0" cy="0"/>
          <a:chOff x="0" y="0"/>
          <a:chExt cx="0" cy="0"/>
        </a:xfrm>
      </p:grpSpPr>
    </p:spTree>
  </p:cSld>
  <p:sldLayoutIdLst>
    <p:sldLayoutId id="1" r:id="rId1"/>
  </p:sldLayoutIdLst>
  <p:txStyles/>
  <p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr>
</p:sldMaster>
""",
            encoding="utf-8",
        )
        (root / "ppt" / "slideMasters" / "_rels" / "slideMaster1.xml.rels").write_text(
            """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>
</Relationships>
""",
            encoding="utf-8",
        )
        (root / "ppt" / "slideLayouts" / "slideLayout1.xml").write_text(
            """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:sldLayout xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
    xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"
    type="blank" preserve="1">
  <p:cSld name="Blank">
    <p:spTree>
      <p:nvGrpSpPr>
        <p:cNvPr id="1" name=""/>
        <p:cNvGrpSpPr/>
        <p:nvPr/>
      </p:nvGrpSpPr>
      <p:grpSpPr>
        <a:xfrm>
          <a:off x="0" y="0"/>
          <a:ext cx="0" cy="0"/>
          <a:chOff x="0" y="0"/>
          <a:chExt cx="0" cy="0"/>
        </a:xfrm>
      </p:grpSpPr>
    </p:spTree>
  </p:cSld>
  <p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr>
</p:sldLayout>
""",
            encoding="utf-8",
        )
        (root / "ppt" / "slideLayouts" / "_rels" / "slideLayout1.xml.rels").write_text(
            """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster" Target="../slideMasters/slideMaster1.xml"/>
</Relationships>
""",
            encoding="utf-8",
        )

        (root / "ppt" / "theme" / "theme1.xml").write_text(
            """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<a:theme xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" name="DocFlow Theme">
  <a:themeElements>
    <a:clrScheme name="DocFlow">
      <a:dk1><a:sysClr val="windowText" lastClr="000000"/></a:dk1>
      <a:lt1><a:sysClr val="window" lastClr="FFFFFF"/></a:lt1>
      <a:dk2><a:srgbClr val="1F2937"/></a:dk2>
      <a:lt2><a:srgbClr val="F3F4F6"/></a:lt2>
      <a:accent1><a:srgbClr val="5C63FF"/></a:accent1>
      <a:accent2><a:srgbClr val="16A34A"/></a:accent2>
      <a:accent3><a:srgbClr val="EB6A00"/></a:accent3>
      <a:accent4><a:srgbClr val="7B4BD7"/></a:accent4>
      <a:accent5><a:srgbClr val="0EA5A7"/></a:accent5>
      <a:accent6><a:srgbClr val="E11D48"/></a:accent6>
      <a:hlink><a:srgbClr val="2563EB"/></a:hlink>
      <a:folHlink><a:srgbClr val="7C3AED"/></a:folHlink>
    </a:clrScheme>
    <a:fontScheme name="DocFlow">
      <a:majorFont><a:latin typeface="Arial"/><a:ea typeface="Arial"/><a:cs typeface="Arial"/></a:majorFont>
      <a:minorFont><a:latin typeface="Arial"/><a:ea typeface="Arial"/><a:cs typeface="Arial"/></a:minorFont>
    </a:fontScheme>
    <a:fmtScheme name="DocFlow">
      <a:fillStyleLst>
        <a:solidFill><a:schemeClr val="accent1"/></a:solidFill>
        <a:solidFill><a:schemeClr val="accent2"/></a:solidFill>
        <a:solidFill><a:schemeClr val="accent3"/></a:solidFill>
      </a:fillStyleLst>
      <a:lnStyleLst>
        <a:ln w="9525"><a:solidFill><a:schemeClr val="dk1"/></a:solidFill></a:ln>
        <a:ln w="12700"><a:solidFill><a:schemeClr val="dk1"/></a:solidFill></a:ln>
        <a:ln w="19050"><a:solidFill><a:schemeClr val="dk1"/></a:solidFill></a:ln>
      </a:lnStyleLst>
      <a:effectStyleLst/>
      <a:bgFillStyleLst/>
    </a:fmtScheme>
  </a:themeElements>
</a:theme>
""",
            encoding="utf-8",
        )

        for i, img_path in enumerate(image_paths, 1):
            target = root / "ppt" / "media" / f"image{i}.png"
            shutil.copyfile(img_path, target)
            (root / "ppt" / "slides" / f"slide{i}.xml").write_text(
                f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:sld xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
    xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">
  <p:cSld>
    <p:spTree>
      <p:nvGrpSpPr>
        <p:cNvPr id="1" name=""/>
        <p:cNvGrpSpPr/>
        <p:nvPr/>
      </p:nvGrpSpPr>
      <p:grpSpPr>
        <a:xfrm>
          <a:off x="0" y="0"/>
          <a:ext cx="0" cy="0"/>
          <a:chOff x="0" y="0"/>
          <a:chExt cx="0" y="0"/>
        </a:xfrm>
      </p:grpSpPr>
      <p:pic>
        <p:nvPicPr>
          <p:cNvPr id="2" name="Reconstruction {i}"/>
          <p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr>
          <p:nvPr/>
        </p:nvPicPr>
        <p:blipFill>
          <a:blip r:embed="rId1"/>
          <a:stretch><a:fillRect/></a:stretch>
        </p:blipFill>
        <p:spPr>
          <a:xfrm>
            <a:off x="0" y="0"/>
            <a:ext cx="{cx}" cy="{cy}"/>
          </a:xfrm>
          <a:prstGeom prst="rect"><a:avLst/></a:prstGeom>
        </p:spPr>
      </p:pic>
    </p:spTree>
  </p:cSld>
  <p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr>
</p:sld>
""",
                encoding="utf-8",
            )
            (root / "ppt" / "slides" / "_rels" / f"slide{i}.xml.rels").write_text(
                """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="../media/image1.png"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>
</Relationships>
""".replace("image1.png", f"image{i}.png"),
                encoding="utf-8",
            )

        with zipfile.ZipFile(output_path, "w", compression=zipfile.ZIP_DEFLATED) as z:
            for file in root.rglob("*"):
                if file.is_file():
                    z.write(file, file.relative_to(root).as_posix())


def export_pptx(model: DocumentModel, output_path: Path, renderer: str = "auto") -> None:
    tmp_dir = output_path.with_suffix("").with_name(output_path.stem + "_pptx_tmp")
    if tmp_dir.exists():
        shutil.rmtree(tmp_dir, ignore_errors=True)
    tmp_dir.mkdir(parents=True, exist_ok=True)
    image_paths: list[Path] = []
    for page in model.pages:
        img = render_page(page, renderer=renderer)
        p = tmp_dir / f"page_{page.index:03d}.png"
        img.save(p)
        image_paths.append(p)
    build_pptx_from_images(image_paths, output_path, slide_size=(model.pages[0].width, model.pages[0].height))
    shutil.rmtree(tmp_dir, ignore_errors=True)


def export_docx(model: DocumentModel, output_path: Path, renderer: str = "auto") -> None:
    tmp_dir = output_path.with_suffix("").with_name(output_path.stem + "_docx_tmp")
    if tmp_dir.exists():
        shutil.rmtree(tmp_dir, ignore_errors=True)
    tmp_dir.mkdir(parents=True, exist_ok=True)
    for page in model.pages:
        img = render_page(page, renderer=renderer)
        img.save(tmp_dir / f"page_{page.index:03d}.png")
    ensure_docx_from_model(model, output_path, rendered_dir=tmp_dir)
    shutil.rmtree(tmp_dir, ignore_errors=True)


def infer_default_output_dir(source: Path, suffix: str = "_docflow_out") -> Path:
    return source.with_name(source.stem + suffix)


def cli_analyze(args: argparse.Namespace) -> None:
    source = Path(args.input)
    ocr = select_ocr_backend(args.ocr_backend)
    model = analyze_path(source, ocr, scale=args.scale)
    out_dir = Path(args.out) if args.out else infer_default_output_dir(source)
    out_dir.mkdir(parents=True, exist_ok=True)
    save_json(out_dir / "analysis.json", model.to_dict())
    if args.render:
        render_model(model, out_dir / "render", renderer=args.renderer)
    print(f"analysis.json -> {out_dir / 'analysis.json'}")


def cli_render(args: argparse.Namespace) -> None:
    model = DocumentModel.from_dict(load_json(Path(args.input_json)))
    out_dir = Path(args.out) if args.out else Path(args.input_json).with_suffix("").with_name(Path(args.input_json).stem + "_render")
    render_model(model, out_dir, renderer=args.renderer)
    print(f"rendered -> {out_dir}")


def cli_process(args: argparse.Namespace) -> None:
    source = Path(args.input)
    out_dir = Path(args.out) if args.out else infer_default_output_dir(source)
    out_dir.mkdir(parents=True, exist_ok=True)
    ocr = select_ocr_backend(args.ocr_backend)
    model = analyze_path(source, ocr, scale=args.scale)
    json_path = out_dir / "analysis.json"
    save_json(json_path, model.to_dict())
    render_dir = out_dir / "render"
    render_model(model, render_dir, renderer=args.renderer)
    export_docx(model, out_dir / "reconstructed.docx", renderer=args.renderer)
    export_pptx(model, out_dir / "reconstructed.pptx", renderer=args.renderer)
    print(f"analysis -> {json_path}")
    print(f"render -> {render_dir}")
    print(f"docx -> {out_dir / 'reconstructed.docx'}")
    print(f"pptx -> {out_dir / 'reconstructed.pptx'}")


def cli_export_pptx(args: argparse.Namespace) -> None:
    model = DocumentModel.from_dict(load_json(Path(args.input_json)))
    export_pptx(model, Path(args.out), renderer=args.renderer)
    print(f"pptx -> {args.out}")


def cli_export_docx(args: argparse.Namespace) -> None:
    model = DocumentModel.from_dict(load_json(Path(args.input_json)))
    export_docx(model, Path(args.out), renderer=args.renderer)
    print(f"docx -> {args.out}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="docflow",
        description="Local pipeline to analyze, reconstruct and export flow-style documents from images, PPTX and DOCX.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("analyze", help="Analyze an input file and emit analysis.json")
    p.add_argument("input", help="Image, PPTX or DOCX path")
    p.add_argument("--out", help="Output directory")
    p.add_argument("--ocr-backend", default="auto", help="auto|none|tesseract")
    p.add_argument("--scale", type=float, default=DEFAULT_SCALE, help="Analysis downscale ratio for image inputs")
    p.add_argument("--renderer", default="auto", help="auto|matplotlib|pil")
    p.add_argument("--render", action="store_true", help="Also render PNG/SVG in the output directory")
    p.set_defaults(func=cli_analyze)

    p = sub.add_parser("render", help="Render a previously saved analysis.json")
    p.add_argument("input_json", help="analysis.json path")
    p.add_argument("--out", help="Output directory")
    p.add_argument("--renderer", default="auto", help="auto|matplotlib|pil")
    p.set_defaults(func=cli_render)

    p = sub.add_parser("process", help="Analyze input and export analysis/render/pptx/docx")
    p.add_argument("input", help="Image, PPTX or DOCX path")
    p.add_argument("--out", help="Output directory")
    p.add_argument("--ocr-backend", default="auto", help="auto|none|tesseract")
    p.add_argument("--scale", type=float, default=DEFAULT_SCALE)
    p.add_argument("--renderer", default="auto", help="auto|matplotlib|pil")
    p.set_defaults(func=cli_process)

    p = sub.add_parser("export-pptx", help="Export PPTX from analysis.json")
    p.add_argument("input_json", help="analysis.json path")
    p.add_argument("--out", required=True, help="Output PPTX path")
    p.add_argument("--renderer", default="auto", help="auto|matplotlib|pil")
    p.set_defaults(func=cli_export_pptx)

    p = sub.add_parser("export-docx", help="Export DOCX from analysis.json")
    p.add_argument("input_json", help="analysis.json path")
    p.add_argument("--out", required=True, help="Output DOCX path")
    p.add_argument("--renderer", default="auto", help="auto|matplotlib|pil")
    p.set_defaults(func=cli_export_docx)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    args.func(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
