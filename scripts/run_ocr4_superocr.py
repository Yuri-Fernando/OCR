"""
run_ocr4_superocr.py — Super OCR Pipeline (v4)
Melhorias sobre OCR3:
  1. OCR por região — cada nó é recortado, upscalado 3x e OCR com PSM específico
  2. EasyOCR — deep learning, melhor em texto sobre fundo colorido
  3. DPI 450 — maior resolução no renderer PPTX
  4. Upscale LANCZOS/ESRGAN antes do OCR global
  5. PSM por tipo de elemento (node, decision, lane, title)
"""
import sys, os, json, re, math, uuid, shutil, difflib
from pathlib import Path
from datetime import datetime
from dataclasses import dataclass
from copy import deepcopy
from typing import List, Optional

sys.path.insert(0, os.getcwd())
os.environ['TESSDATA_PREFIX'] = os.path.join(os.getcwd(), 'tessdata')

import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
from skimage.filters import threshold_sauvola
import matplotlib; matplotlib.use('Agg')
import pdfplumber, fitz
from pdf2image import convert_from_path
import pytesseract
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
from pptx import Presentation as PptxPrs
import docx as python_docx
from jiwer import wer, cer
from rapidfuzz import fuzz
from reportlab.pdfgen import canvas as rl_canvas
from reportlab.lib.pagesizes import A4
import pandas as pd


class NumpyEncoder(json.JSONEncoder):
    """Converte tipos numpy para Python nativo antes de serializar JSON."""
    def default(self, obj):
        if isinstance(obj, np.integer):
            return int(obj)
        if isinstance(obj, np.floating):
            return float(obj)
        if isinstance(obj, np.ndarray):
            return obj.tolist()
        return super().default(obj)


from scripts.docflow import (
    analyze_image_path as df_analyze_image, analyze_pptx_path as df_analyze_pptx,
    DocumentModel, TesseractOCRBackend, render_page_svg,
)

DOCFLOW_OK = True

# ── EasyOCR (opcional) ──────────────────────────────────────
EASY_OK = False
easy_reader = None
# EasyOCR desativado temporariamente — hang no Windows ao carregar modelo do cache
# try:
#     import easyocr
#     easy_reader = easyocr.Reader(['pt', 'en'], gpu=False, verbose=False)
#     EASY_OK = True
# except Exception as _e:
#     pass

# ── ESRGAN desativado ── conflito de memória PyTorch+EasyOCR no Windows
# Usando LANCZOS como fallback (qualidade adequada para RegionOCR)
ESRGAN_OK = False
esrgan_model = None

_poppler = os.path.join(os.getcwd(), 'poppler_bin', 'poppler-24.08.0', 'Library', 'bin')
CONFIG = {
    'output_dir': 'ocr4_output',
    'dpi': 450,                   # ← DPI aumentado
    'lang': 'por+eng',
    'confidence_min': 20,         # ← limiar mais baixo para capturar mais texto
    'upscale_factor': 3,          # ← fator de upscale nos crops de região
    'poppler_path': _poppler if os.path.exists(_poppler) else None,
}
Path(CONFIG['output_dir']).mkdir(exist_ok=True)


@dataclass
class OCRSpan:
    text: str
    x1: float; y1: float; x2: float; y2: float
    confidence: float
    engine: str


# ══════════════════════════════════════════════════════════════
# S1 — INGESTOR
# ══════════════════════════════════════════════════════════════
class DocumentIngester:
    TYPES = {
        'image': {'.png', '.jpg', '.jpeg', '.bmp', '.tiff', '.tif', '.webp'},
        'pdf': {'.pdf'}, 'pptx': {'.pptx'}, 'docx': {'.docx'},
    }

    def detect(self, path):
        ext = path.suffix.lower()
        for t, exts in self.TYPES.items():
            if ext in exts:
                return t
        raise ValueError(f'Nao suportado: {ext}')

    def load(self, path):
        path = Path(path)
        doc = getattr(self, f'_load_{self.detect(path)}')(path)
        doc['file_name'] = path.name
        doc['file_stem'] = path.stem
        return doc

    def _load_image(self, path):
        img = Image.open(path).convert('RGB')
        return {
            'type': 'image', 'path': str(path),
            'pages': [{'index': 1, 'image': img, 'native_text': None,
                       'native_shapes': [], 'tables': [],
                       'meta': {'w': img.width, 'h': img.height, 'has_text_layer': False}}],
            'meta': {'pages': 1}
        }

    def _load_pptx(self, path):
        prs = PptxPrs(str(path))
        W = int(prs.slide_width.pt * 96 / 72)
        H = int(prs.slide_height.pt * 96 / 72)
        pages = []
        for si, slide in enumerate(prs.slides, 1):
            texts, shapes = [], []
            for sh in slide.shapes:
                info = {
                    'id': sh.shape_id, 'name': sh.name,
                    'left': int(sh.left or 0), 'top': int(sh.top or 0),
                    'width': int(sh.width or 0), 'height': int(sh.height or 0),
                    'shape_type': str(sh.shape_type), 'text': '',
                    'fill_color': None, 'font_size': None, 'bold': False
                }
                if sh.has_text_frame:
                    parts = []
                    for para in sh.text_frame.paragraphs:
                        for run in para.runs:
                            parts.append(run.text)
                            if run.font.size:
                                info['font_size'] = run.font.size.pt
                            if run.font.bold:
                                info['bold'] = True
                    info['text'] = ' '.join(parts).strip()
                    if info['text']:
                        texts.append(info['text'])
                try:
                    fc = sh.fill.fore_color
                    if fc.type is not None:
                        info['fill_color'] = f'#{fc.rgb}'
                except:
                    pass
                shapes.append(info)

            # Renderer PIL com DPI elevado
            scale = CONFIG['dpi'] / 96
            RW = int(W * scale); RH = int(H * scale)
            img = Image.new('RGB', (RW, RH), (255, 255, 255))
            draw = ImageDraw.Draw(img)
            try:
                font_sm = ImageFont.truetype('arial.ttf', int(13 * scale))
                font_lg = ImageFont.truetype('arial.ttf', int(18 * scale))
            except Exception:
                font_sm = font_lg = ImageFont.load_default()
            EMU2PX = CONFIG['dpi'] / 914400
            for sh in shapes:
                try:
                    x0 = int((sh['left'] or 0) * EMU2PX)
                    y0 = int((sh['top'] or 0) * EMU2PX)
                    x1 = x0 + int((sh['width'] or 0) * EMU2PX)
                    y1 = y0 + int((sh['height'] or 0) * EMU2PX)
                    fill = (240, 240, 240)
                    if sh.get('fill_color'):
                        hx = sh['fill_color'].lstrip('#')
                        if len(hx) == 6:
                            fill = tuple(int(hx[i:i+2], 16) for i in (0, 2, 4))
                    if x1 > x0 and y1 > y0:
                        draw.rectangle([x0, y0, x1, y1], fill=fill,
                                       outline=(80, 80, 80), width=max(1, int(scale)))
                    if sh.get('text'):
                        fn = font_lg if (sh.get('font_size') or 0) >= 18 else font_sm
                        draw.text((x0 + int(4 * scale), y0 + int(4 * scale)),
                                  sh['text'][:300], fill=(10, 10, 10), font=fn)
                except Exception:
                    pass
            pages.append({
                'index': si, 'image': img,
                'native_text': '\n'.join(texts), 'native_shapes': shapes, 'tables': [],
                'meta': {'w': RW, 'h': RH, 'shape_count': len(shapes), 'has_text_layer': bool(texts)}
            })
        return {'type': 'pptx', 'path': str(path), 'pages': pages,
                'meta': {'total_slides': len(pages), 'slide_w': W, 'slide_h': H}}

    def _load_pdf(self, path):
        pages = []
        native = {}
        try:
            with pdfplumber.open(path) as pdf:
                for i, pg in enumerate(pdf.pages, 1):
                    native[i] = {'text': pg.extract_text() or '', 'tables': pg.extract_tables() or []}
        except:
            pass
        imgs = []
        try:
            imgs = convert_from_path(str(path), dpi=CONFIG['dpi'], poppler_path=CONFIG['poppler_path'])
        except:
            try:
                doc = fitz.open(str(path))
                for pg in doc:
                    mat = fitz.Matrix(CONFIG['dpi'] / 72, CONFIG['dpi'] / 72)
                    pix = pg.get_pixmap(matrix=mat)
                    imgs.append(Image.frombytes('RGB', [pix.width, pix.height], pix.samples))
            except:
                pass
        for i, img in enumerate(imgs, 1):
            n = native.get(i, {})
            pages.append({
                'index': i, 'image': img,
                'native_text': n.get('text'), 'native_shapes': [], 'tables': n.get('tables', []),
                'meta': {'w': img.width, 'h': img.height, 'has_text_layer': bool(n.get('text', '').strip())}
            })
        return {'type': 'pdf', 'path': str(path), 'pages': pages, 'meta': {'total_pages': len(pages)}}

    def _load_docx(self, path):
        doc = python_docx.Document(str(path))
        paras, tables = [], []
        for p in doc.paragraphs:
            if not p.text.strip():
                continue
            paras.append({
                'text': p.text, 'style': p.style.name,
                'bold': any(r.bold for r in p.runs),
                'font_size': next((r.font.size.pt for r in p.runs if r.font.size), None)
            })
        for t in doc.tables:
            tables.append([[c.text.strip() for c in r.cells] for r in t.rows])
        native = '\n'.join(p['text'] for p in paras)
        img = Image.new('RGB', (1100, max(800, 60 * len(paras))), (255, 255, 255))
        return {
            'type': 'docx', 'path': str(path),
            'pages': [{'index': 1, 'image': img, 'native_text': native,
                       'native_shapes': paras, 'tables': tables,
                       'meta': {'w': 1100, 'h': max(800, 60 * len(paras)), 'has_text_layer': True}}],
            'meta': {'paragraphs': len(paras), 'tables': len(tables)}
        }


ingester = DocumentIngester()


# ══════════════════════════════════════════════════════════════
# S2 — PRÉ-PROCESSADOR (com upscale + sharpen + denoise)
# ══════════════════════════════════════════════════════════════
class Preprocessor:
    def p2c(self, img):
        return cv2.cvtColor(np.array(img.convert('RGB')), cv2.COLOR_RGB2BGR)

    def c2p(self, a):
        if a.ndim == 2:
            return Image.fromarray(a, 'L').convert('RGB')
        return Image.fromarray(cv2.cvtColor(a, cv2.COLOR_BGR2RGB))

    def upscale(self, img, factor=2):
        """Upscale com ESRGAN (se disponível) ou LANCZOS"""
        if ESRGAN_OK and esrgan_model and factor == 2:
            try:
                from super_image import ImageLoader
                import torch
                inputs = ImageLoader.load_image(img)
                with torch.no_grad():
                    preds = esrgan_model(inputs)
                preds_np = preds.squeeze().permute(1, 2, 0).clamp(0, 1).numpy()
                return Image.fromarray((preds_np * 255).astype(np.uint8))
            except Exception:
                pass
        return img.resize((img.width * factor, img.height * factor), Image.LANCZOS)

    def sharpen(self, img):
        """Aumenta nitidez para OCR"""
        enh = ImageEnhance.Sharpness(img)
        return enh.enhance(2.0)

    def denoise(self, img):
        """Remove ruído preservando bordas"""
        a = self.p2c(img)
        d = cv2.fastNlMeansDenoisingColored(a, None, 7, 7, 7, 21)
        return self.c2p(d)

    def otsu(self, img):
        g = cv2.cvtColor(self.p2c(img), cv2.COLOR_BGR2GRAY)
        _, t = cv2.threshold(g, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        return self.c2p(t)

    def adaptive(self, img):
        g = cv2.cvtColor(self.p2c(img), cv2.COLOR_BGR2GRAY)
        t = cv2.adaptiveThreshold(g, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 21, 10)
        return self.c2p(t)

    def sauvola(self, img):
        # float32 em vez de float64 — reduz memória pela metade (91MB → 45MB para DPI 450)
        a = np.array(img.convert('L'), dtype=np.float32)
        th = threshold_sauvola(a, window_size=31)
        return self.c2p((a > th).astype(np.uint8) * 255)

    def clahe(self, img):
        a = cv2.cvtColor(self.p2c(img), cv2.COLOR_BGR2LAB)
        cl = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(8, 8))
        a[:, :, 0] = cl.apply(a[:, :, 0])
        return self.c2p(cv2.cvtColor(a, cv2.COLOR_LAB2BGR))

    def best_for_ocr(self, img):
        """Escolhe o melhor pré-processamento testando todos"""
        # Para imagens pequenas, upscale primeiro
        if img.width < 800:
            img = self.upscale(img, factor=2)
        img_sharp = self.sharpen(img)
        # Sauvola usa float32 mas ainda é pesado — pula para imagens maiores que 4M pixels
        large = (img_sharp.width * img_sharp.height) > 4_000_000
        vs = {
            'otsu': self.otsu(img_sharp),
            'adaptive': self.adaptive(img_sharp),
            'clahe': self.clahe(img_sharp),
            'clahe_otsu': self.otsu(self.clahe(img_sharp)),
        }
        if not large:
            vs['sauvola'] = self.sauvola(img_sharp)
        best_n, best_i, best_l = 'otsu', vs['otsu'], 0
        for n, v in vs.items():
            try:
                txt = pytesseract.image_to_string(v, lang=CONFIG['lang'], config='--psm 3 --oem 3')
                l = len(txt.strip())
                if l > best_l:
                    best_l, best_n, best_i = l, n, v
            except:
                pass
        return best_n, best_i


preprocessor = Preprocessor()


# ══════════════════════════════════════════════════════════════
# S3 — MULTI-ENGINE OCR (Tesseract PSM 3/6/11 + EasyOCR)
# ══════════════════════════════════════════════════════════════
class MultiEngineOCR:
    def _tess(self, img, psm=3, oem=3):
        cfg = f'--psm {psm} --oem {oem} -l {CONFIG["lang"]}'
        try:
            d = pytesseract.image_to_data(img, config=cfg, output_type=pytesseract.Output.DICT)
        except:
            return []
        spans = []
        for i in range(len(d['text'])):
            t = str(d['text'][i]).strip()
            if not t:
                continue
            try:
                conf = float(d['conf'][i])
            except:
                conf = -1
            if conf < CONFIG['confidence_min']:
                continue
            x, y, w, h = float(d['left'][i]), float(d['top'][i]), float(d['width'][i]), float(d['height'][i])
            spans.append(OCRSpan(t, x, y, x + w, y + h, conf, f'tess_psm{psm}'))
        return spans

    def _easyocr(self, img):
        """EasyOCR — deep learning, melhor em fundos coloridos"""
        if not EASY_OK or easy_reader is None:
            return []
        try:
            arr = np.array(img.convert('RGB'))
            results = easy_reader.readtext(arr, detail=1, paragraph=False)
            spans = []
            for bbox, text, conf in results:
                if conf < (CONFIG['confidence_min'] / 100) or not text.strip():
                    continue
                xs = [p[0] for p in bbox]; ys = [p[1] for p in bbox]
                spans.append(OCRSpan(
                    text=text,
                    x1=min(xs), y1=min(ys), x2=max(xs), y2=max(ys),
                    confidence=round(conf * 100, 1),
                    engine='easyocr'
                ))
            return spans
        except Exception as e:
            print(f'  [!] EasyOCR: {e}')
            return []

    def extract_all(self, img):
        r = {}
        for psm in [3, 6, 11]:
            r[f'tess_psm{psm}'] = self._tess(img, psm)
        if EASY_OK:
            r['easyocr'] = self._easyocr(img)
        return r

    def fuse(self, all_spans):
        flat = [s for sp in all_spans.values() for s in sp]
        if not flat:
            return []
        flat.sort(key=lambda s: s.confidence, reverse=True)
        kept = []
        for s in flat:
            skip = False
            for k in kept:
                ix1 = max(s.x1, k.x1); iy1 = max(s.y1, k.y1)
                ix2 = min(s.x2, k.x2); iy2 = min(s.y2, k.y2)
                if ix2 > ix1 and iy2 > iy1:
                    ia = (ix2 - ix1) * (iy2 - iy1)
                    sa = max(1, (s.x2 - s.x1) * (s.y2 - s.y1))
                    if ia / sa > 0.45:
                        skip = True
                        break
            if not skip:
                kept.append(s)
        return sorted(kept, key=lambda s: (s.y1, s.x1))

    def best_text(self, all_spans):
        if not all_spans:
            return ''
        bk = max(all_spans, key=lambda k: sum(len(s.text) for s in all_spans[k]))
        spans = all_spans[bk]
        lines, cy, cl = [], None, []
        for s in sorted(spans, key=lambda s: (round(s.y1 / 10), s.x1)):
            if cy is None or abs(s.y1 - cy) > 12:
                if cl:
                    lines.append(' '.join(cl))
                cl = [s.text]; cy = s.y1
            else:
                cl.append(s.text)
        if cl:
            lines.append(' '.join(cl))
        return '\n'.join(lines)

    def engine_stats(self, all_spans):
        rows = []
        for eng, sps in all_spans.items():
            rows.append({'engine': eng, 'spans': len(sps),
                         'chars': sum(len(s.text) for s in sps),
                         'avg_conf': round(np.mean([s.confidence for s in sps]), 1) if sps else 0})
        return pd.DataFrame(rows).sort_values('chars', ascending=False)


multi_ocr = MultiEngineOCR()


# ══════════════════════════════════════════════════════════════
# S3b — OCR POR REGIÃO (NOVA CLASSE)
# Crop cada nó detectado → upscale 3x → OCR com PSM específico
# ══════════════════════════════════════════════════════════════
class RegionOCR:
    # PSM ideal por tipo de elemento
    PSM_MAP = {
        'title':    ('--psm 7 --oem 3', 1.5),   # linha única, upscale leve
        'lane':     ('--psm 5 --oem 3', 4),      # texto vertical
        'decision': ('--psm 8 --oem 3', 4),      # palavra única (diamond)
        'phase':    ('--psm 6 --oem 3', 3),      # bloco de texto
        'node':     ('--psm 6 --oem 3', 3),      # bloco de texto (default)
        'note':     ('--psm 6 --oem 3', 3),
        'section':  ('--psm 6 --oem 3', 2),
    }
    PAD = 10  # px de padding ao redor do crop

    def _cfg_for(self, role, shape):
        if shape == 'diamond' or role == 'decision':
            return self.PSM_MAP['decision']
        return self.PSM_MAP.get(role, self.PSM_MAP['node'])

    def _crop_node(self, img, node):
        """Recorta e upscala o crop do nó"""
        x = node.get('position', {}).get('x', 0)
        y = node.get('position', {}).get('y', 0)
        w = node.get('size', {}).get('w', 0)
        h = node.get('size', {}).get('h', 0)
        if w < 5 or h < 5:
            return None
        pad = self.PAD
        box = (max(0, x - pad), max(0, y - pad),
               min(img.width, x + w + pad), min(img.height, y + h + pad))
        crop = img.crop(box)
        if crop.width < 5 or crop.height < 5:
            return None
        return crop

    def _ocr_crop(self, crop, cfg, scale):
        """Upscala + pré-processa + OCR no crop"""
        # Upscale com fator determinado por PSM
        factor = max(1, int(scale))
        if factor > 1:
            crop = crop.resize(
                (crop.width * factor, crop.height * factor), Image.LANCZOS
            )
        # Sharpen
        crop = ImageEnhance.Sharpness(crop).enhance(2.0)
        # Converte para escala de cinza e binariza
        arr = np.array(crop.convert('L'))
        _, bw = cv2.threshold(arr, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        crop_bw = Image.fromarray(bw).convert('RGB')

        # Tess com PSM específico
        try:
            raw = pytesseract.image_to_string(
                crop_bw, lang=CONFIG['lang'], config=cfg
            ).strip()
        except:
            raw = ''

        # EasyOCR no crop colorido (se disponível e texto não extraído)
        if EASY_OK and easy_reader and not raw:
            try:
                arr_rgb = np.array(crop)
                results = easy_reader.readtext(arr_rgb, detail=0, paragraph=True)
                raw = ' '.join(results).strip()
            except:
                pass

        return raw

    def enrich_nodes(self, nodes, orig_img):
        """
        Para cada nó, faz OCR dedicado na região.
        Substitui o texto se o resultado for mais longo (mais informação).
        """
        enriched = deepcopy(nodes)
        for n in enriched:
            crop = self._crop_node(orig_img, n)
            if crop is None:
                continue
            role = n.get('role', 'node')
            shape = n.get('shape', 'rectangle')
            cfg, scale = self._cfg_for(role, shape)
            region_text = self._ocr_crop(crop, cfg, scale)
            if region_text:
                old_text = n.get('text', '')
                # Usa o texto da região se for maior ou se o atual for ruim
                if len(region_text) > len(old_text) or not old_text:
                    n['text'] = region_text
                    n['ocr_source'] = 'region_ocr'
        return enriched

    def node_confidences(self, nodes, orig_img):
        """Retorna confiança média do Tesseract por região"""
        confs = []
        for n in nodes:
            crop = self._crop_node(orig_img, n)
            if crop is None:
                continue
            role = n.get('role', 'node')
            shape = n.get('shape', 'rectangle')
            cfg, scale = self._cfg_for(role, shape)
            factor = max(1, int(scale))
            if factor > 1:
                crop = crop.resize((crop.width * factor, crop.height * factor), Image.LANCZOS)
            try:
                d = pytesseract.image_to_data(crop, config=cfg, output_type=pytesseract.Output.DICT)
                cs = [float(c) for c in d['conf'] if float(c) > 0]
                if cs:
                    confs.extend(cs)
            except:
                pass
        return round(float(np.mean(confs)), 1) if confs else 0.0


region_ocr = RegionOCR()


# ══════════════════════════════════════════════════════════════
# S4 — ANÁLISE ESTRUTURAL
# ══════════════════════════════════════════════════════════════
class StructureAnalyzer:
    def _docflow(self, path, kind):
        try:
            ocr = TesseractOCRBackend(lang=CONFIG['lang'])
            if kind == 'image':
                m = df_analyze_image(Path(path), ocr)
            else:
                m = df_analyze_pptx(Path(path), ocr)
            return m.to_dict()
        except Exception as e:
            print(f'  [!] docflow: {e}')
            return None

    def analyze_page(self, page, doc_path, doc_type):
        r = {'page_index': page['index'], 'nodes': [], 'connectors': [],
             'tables': page.get('tables', []), 'docflow_model': None}
        if doc_type in ('image', 'pptx'):
            df = self._docflow(doc_path, doc_type)
            if df:
                r['docflow_model'] = df
                pi = page['index'] - 1
                pgs = df.get('pages', [])
                if pi < len(pgs):
                    pg = pgs[pi]
                    r['nodes'] = pg.get('nodes', [])
                    r['connectors'] = pg.get('connectors', [])
        if doc_type == 'pptx' and page.get('native_shapes'):
            scale = 96 / 914400
            nn = []
            for sh in page['native_shapes']:
                if not sh.get('text'):
                    continue
                l, t, w, h = sh['left'], sh['top'], sh['width'], sh['height']
                nn.append({
                    'id': f'native_{sh["id"]}', 'role': 'node', 'text': sh['text'],
                    'bbox': [l * scale, t * scale, (l + w) * scale, (t + h) * scale],
                    'fill': sh.get('fill_color', '#ffffff'),
                    'font_size': sh.get('font_size', 12), 'bold': sh.get('bold', False),
                    'source': 'native_xml'
                })
            if not r['nodes']:
                r['nodes'] = nn
            else:
                et = {n.get('text', '').lower() for n in r['nodes']}
                for n in nn:
                    if n['text'].lower() not in et:
                        n['source'] = 'native_extra'
                        r['nodes'].append(n)
        return r

    def infer_class(self, struct, doc_type):
        nodes = struct.get('nodes', [])
        conns = struct.get('connectors', [])
        tables = struct.get('tables', [])
        if len(conns) > 3 and len(nodes) > 5:
            roles = {n.get('role', '') for n in nodes}
            return 'swimlane_flowchart' if ('lane' in roles or 'phase' in roles) else 'flowchart'
        if tables:
            return 'table_document'
        if doc_type == 'pptx':
            return 'presentation'
        if doc_type == 'docx':
            return 'text_document'
        if doc_type == 'pdf':
            return 'pdf_document'
        return 'mixed_document'


struct_analyzer = StructureAnalyzer()


# ══════════════════════════════════════════════════════════════
# S4b — MANIFEST BUILDER
# ══════════════════════════════════════════════════════════════
class ReplicationManifest:
    def _node_spec(self, n, pw, ph):
        bb = n.get('bbox', [0, 0, 0, 0])
        x1, y1, x2, y2 = [float(v) for v in bb[:4]] if len(bb) >= 4 else [0, 0, 0, 0]
        w = max(0, x2 - x1); h = max(0, y2 - y1)
        return {
            'id': n.get('id', f'n_{uuid.uuid4().hex[:6]}'), 'role': n.get('role', 'node'),
            'text': n.get('text', '').strip(),
            'shape': 'diamond' if n.get('role') == 'decision' else 'rectangle',
            'position': {'x': round(x1, 1), 'y': round(y1, 1)},
            'size': {'w': round(w, 1), 'h': round(h, 1)},
            'position_pct': {'x': round(x1 / max(1, pw) * 100, 1), 'y': round(y1 / max(1, ph) * 100, 1)},
            'fill_color': n.get('fill', '#ffffff'), 'stroke_color': n.get('stroke', '#000000'),
            'stroke_width': n.get('stroke_width', 1.5), 'font_size': n.get('font_size', 12),
            'text_color': n.get('text_color', '#000000'), 'bold': n.get('bold', False),
            'source': n.get('source', 'docflow')
        }

    def _conn_spec(self, c):
        pts = c.get('points', [])
        return {
            'id': c.get('id', f'c_{uuid.uuid4().hex[:6]}'),
            'from_node': None, 'to_node': None, 'label': '',
            'style': 'arrow' if c.get('arrow_end', True) else 'line',
            'dashed': c.get('dashed', False), 'color': c.get('stroke', '#222222'),
            'waypoints': [[round(p[0], 1), round(p[1], 1)] for p in pts]
        }

    def _prompt(self, m):
        dc = m['document_class']; title = m['title'] or m['file_name']
        s = m['summary']; cv = m['canvas']
        lines = [
            f'# Instrucoes de Reconstrucao (SuperOCR v4): {title}', '',
            f'**Tipo:** {dc}', f'**Canvas:** {cv["width"]}x{cv["height"]} px',
            f'**Elementos:** {s["total_nodes"]} nos, {s["total_connectors"]} conectores',
            f'**OCR engines:** Tesseract PSM3/6/11 + EasyOCR + RegionOCR',
            f'**Confianca:** {s["extraction_confidence"]}%', ''
        ]
        if dc == 'swimlane_flowchart':
            if m['phases']:
                lines.append(f'**Fases ({len(m["phases"])}):**')
                for p in m['phases']:
                    lines.append(f'- {p["text"]} (cor: {p["fill_color"]})')
            if m['lanes']:
                lines.append(f'**Raias ({len(m["lanes"])}):**')
                for ll in m['lanes']:
                    lines.append(f'- {ll["text"]}')
        lines += ['', '## Para o Agente AI', '',
                  'Leia replication_manifest.json:',
                  '- nodes[]: texto, forma, cor, posicao, tamanho de cada elemento',
                  '  * ocr_source="region_ocr" = texto extraido por OCR dedicado naquele elemento',
                  '- connectors[]: origem, destino, label de cada seta',
                  '- tables[]: dados celula por celula',
                  '- phases[], lanes[]: estrutura do diagrama',
                  'Posicoes em pixels 96dpi. Para EMU: multiplique por 9144.',
                  'Use python-pptx/python-docx/reportlab para reconstruir.']
        return '\n'.join(lines)

    def build(self, doc, page, struct, ocr_spans, ocr_text):
        dt = doc['type']
        dc = struct_analyzer.infer_class(struct, dt)
        pw = page['meta'].get('w', 1280)
        ph = page['meta'].get('h', 720)
        raw_nodes = struct.get('nodes', [])
        node_specs = [self._node_spec(n, pw, ph) for n in raw_nodes]
        phases = [n for n in node_specs if n['role'] in ('phase', 'title_band')]
        lanes = [n for n in node_specs if n['role'] == 'lane']
        nodes = [n for n in node_specs if n['role'] not in ('phase', 'title_band', 'lane')]
        conns = [self._conn_spec(c) for c in struct.get('connectors', [])]
        title_n = next((n for n in node_specs if n['role'] == 'title' and n['text']), None)
        title = (title_n['text'].split('\n')[0][:120] if title_n
                 else (page.get('native_text') or '').split('\n')[0][:120])
        text_blocks = [
            {'text': s.text, 'bbox': [round(s.x1, 1), round(s.y1, 1), round(s.x2, 1), round(s.y2, 1)],
             'confidence': round(s.confidence, 1), 'engine': s.engine}
            for s in ocr_spans
        ]
        cfs = [s.confidence for s in ocr_spans if s.confidence > 0]
        avg_conf = round(float(np.mean(cfs)), 1) if cfs else 0.0
        m = {
            'manifest_version': '2.0', 'ocr_version': 'superocr_v4',
            'generated_at': datetime.now().isoformat(),
            'file_name': doc['file_name'], 'file_path': doc['path'],
            'document_type': dt, 'document_class': dc, 'title': title.strip(),
            'page_index': page['index'],
            'canvas': {'width': pw, 'height': ph, 'dpi': CONFIG['dpi'],
                       'aspect_ratio': round(pw / max(1, ph), 3)},
            'phases': phases, 'lanes': lanes, 'nodes': nodes, 'connectors': conns,
            'tables': [
                {'index': i, 'rows': t, 'row_count': len(t),
                 'col_count': max((len(r) for r in t), default=0)}
                for i, t in enumerate(struct.get('tables', []))
            ],
            'text_blocks': text_blocks, 'full_text': ocr_text,
            'native_text': page.get('native_text') or '',
            'summary': {
                'total_nodes': len(nodes), 'total_phases': len(phases),
                'total_lanes': len(lanes), 'total_connectors': len(conns),
                'total_tables': len(struct.get('tables', [])),
                'total_text_blocks': len(text_blocks),
                'extraction_confidence': avg_conf,
                'region_ocr_nodes': 0,  # preenchido pelo RegionOCR
                'has_native_text': bool((page.get('native_text') or '').strip()),
                'has_text_layer': page.get('meta', {}).get('has_text_layer', False),
            },
            'missing_elements': []
        }
        if avg_conf < 50:
            m['missing_elements'].append(f'Baixa confianca OCR global ({avg_conf:.0f}%)')
        if dc == 'swimlane_flowchart' and not phases:
            m['missing_elements'].append('Fases nao detectadas')
        m['reconstruction_prompt'] = self._prompt(m)
        return m


manifest_builder = ReplicationManifest()


# ══════════════════════════════════════════════════════════════
# S5 — PÓS-PROCESSADOR
# ══════════════════════════════════════════════════════════════
class PostProcessor:
    def clean(self, t):
        t = re.sub(r'\s{2,}', ' ', t)
        return '\n'.join(l for l in t.splitlines() if len(l.strip()) > 1 or l.strip().isalnum())

    def enrich_nodes_global(self, nodes, spans):
        """Enriquece nós com spans globais (OCR3 legacy)"""
        en = deepcopy(nodes)
        for n in en:
            if n.get('text'):
                continue
            x1 = n['position']['x']; y1 = n['position']['y']
            x2 = x1 + n['size']['w']; y2 = y1 + n['size']['h']
            cands = [s for s in spans
                     if s.x1 >= x1 - 5 and s.y1 >= y1 - 5
                     and s.x2 <= x2 + 5 and s.y2 <= y2 + 5]
            if cands:
                best = max(cands, key=lambda s: s.confidence)
                n['text'] = best.text; n['ocr_filled'] = True
        return en

    def finalize(self, m, spans, orig_img=None):
        m = deepcopy(m)
        m['nodes'] = self.enrich_nodes_global(m['nodes'], spans)

        # REGIÃO OCR — passo principal do SuperOCR
        if orig_img is not None and m['document_type'] == 'image':
            print('      [RegionOCR] enriquecendo nós com OCR por região...')
            m['nodes'] = region_ocr.enrich_nodes(m['nodes'], orig_img)
            region_count = sum(1 for n in m['nodes'] if n.get('ocr_source') == 'region_ocr')
            m['summary']['region_ocr_nodes'] = region_count
            print(f'      [RegionOCR] {region_count}/{len(m["nodes"])} nós enriquecidos')

        ft = self.clean(m.get('full_text', ''))
        m['full_text'] = ft if ft.strip() else (m.get('native_text') or '')
        m['extraction_mode'] = 'ocr' if ft.strip() else ('native' if m.get('native_text') else 'none')
        filled = sum(1 for n in m['nodes'] if n.get('text'))
        m['summary']['nodes_with_text'] = filled
        m['summary']['nodes_empty'] = len(m['nodes']) - filled
        return m


pp = PostProcessor()


# ══════════════════════════════════════════════════════════════
# S6 — EXPORTADOR
# ══════════════════════════════════════════════════════════════
class Exporter:
    def save_all(self, m, out_dir, orig_img=None, proc_img=None, df_model=None):
        out_dir.mkdir(parents=True, exist_ok=True)
        outs = {}
        p = out_dir / 'replication_manifest.json'
        with open(p, 'w', encoding='utf-8') as f:
            json.dump(m, f, ensure_ascii=False, indent=2, cls=NumpyEncoder)
        outs['manifest_json'] = str(p)
        (out_dir / 'reconstruction_prompt.md').write_text(m.get('reconstruction_prompt', ''), encoding='utf-8')
        (out_dir / 'extracted_text.txt').write_text(m.get('full_text', ''), encoding='utf-8')
        (out_dir / 'structured.md').write_text(self._md(m), encoding='utf-8')
        if orig_img:
            orig_img.save(out_dir / 'original.png')
        if proc_img:
            proc_img.save(out_dir / 'preprocessed.png')
        if df_model and DOCFLOW_OK:
            try:
                dm = DocumentModel.from_dict(df_model)
                for pg in dm.pages:
                    sf = out_dir / f'page_{pg.index:03d}.svg'
                    sf.write_text(render_page_svg(pg), encoding='utf-8')
                outs['svg'] = str(out_dir / 'page_001.svg')
            except Exception as e:
                print(f'  [!] SVG: {e}')
        try:
            doc2 = python_docx.Document()
            doc2.add_heading(m.get('title') or m['file_name'], 0)
            doc2.add_paragraph(f'Tipo: {m["document_class"]} | Conf: {m["summary"]["extraction_confidence"]}%')
            if m['phases']:
                doc2.add_heading('Fases', 1)
                for p2 in m['phases']:
                    doc2.add_paragraph(f'{p2["text"]} ({p2["fill_color"]})', style='List Bullet')
            if m['nodes']:
                doc2.add_heading('Elementos', 1)
                for n in m['nodes']:
                    if n.get('text'):
                        src = ' [region]' if n.get('ocr_source') == 'region_ocr' else ''
                        doc2.add_paragraph(f'[{n["role"]}] {n["text"]}{src}', style='List Bullet')
            if m.get('full_text'):
                doc2.add_heading('Texto', 1)
                doc2.add_paragraph(m['full_text'][:5000])
            df2 = out_dir / 'reconstructed.docx'
            doc2.save(str(df2))
            outs['docx'] = str(df2)
        except Exception as e:
            print(f'  [!] DOCX: {e}')
        try:
            pdf_f = out_dir / 'extracted.pdf'
            c = rl_canvas.Canvas(str(pdf_f), pagesize=A4)
            W2, H2 = A4
            c.setFont('Helvetica-Bold', 12)
            c.drawString(40, H2 - 50, (m.get('title') or m['file_name'])[:80])
            c.setFont('Helvetica', 9)
            y2 = H2 - 75
            c.drawString(40, y2, f'Tipo: {m["document_class"]} | Conf: {m["summary"]["extraction_confidence"]}%')
            y2 -= 20
            to = c.beginText(40, y2)
            to.setFont('Helvetica', 8)
            for line in (m.get('full_text') or m.get('native_text', ''))[:3000].splitlines():
                to.textLine(line[:120])
                y2 -= 10
                if y2 < 60:
                    c.drawText(to); c.showPage()
                    to = c.beginText(40, H2 - 50); to.setFont('Helvetica', 8); y2 = H2 - 50
            c.drawText(to); c.save()
            outs['pdf'] = str(pdf_f)
        except Exception as e:
            print(f'  [!] PDF: {e}')
        return outs

    def _md(self, m):
        lines = [
            f'# {m.get("title") or m["file_name"]}',
            f'**Tipo:** {m["document_class"]} | **Conf:** {m["summary"]["extraction_confidence"]}% | **OCR:** SuperOCR v4', ''
        ]
        if m['phases']:
            lines.append('## Fases')
            for p in m['phases']:
                lines.append(f'- **{p["text"]}** (cor: {p["fill_color"]})')
            lines.append('')
        if m['lanes']:
            lines.append('## Raias')
            for l in m['lanes']:
                lines.append(f'- {l["text"]}')
            lines.append('')
        if m['nodes']:
            lines.append('## Elementos')
            for n in m['nodes']:
                if n.get('text'):
                    src = ' `[region]`' if n.get('ocr_source') == 'region_ocr' else ''
                    lines.append(f'- [{n["role"]}] {n["text"]}{src}')
            lines.append('')
        if m.get('full_text'):
            lines += ['## Texto Extraido', m['full_text']]
        return '\n'.join(lines)


exporter = Exporter()


# ══════════════════════════════════════════════════════════════
# COMPARADOR
# ══════════════════════════════════════════════════════════════
class Comparator:
    def _n(self, t):
        return re.sub(r'\s+', ' ', re.sub(r'[^\w\sÀ-ɏ]', '', t.strip().lower()))

    def metrics(self, ref, hyp, mode='ocr'):
        if not ref.strip():
            return {'wer': None, 'cer': None, 'fuzzy': None, 'accuracy_pct': None, 'note': 'Sem GT'}
        if mode == 'native':
            return {'wer': 0.0, 'cer': 0.0, 'fuzzy_ratio': 100, 'accuracy_pct': 100.0,
                    'ref_chars': len(ref), 'hyp_chars': len(hyp), 'note': 'native_text'}
        if not hyp.strip():
            return {'wer': 1.0, 'cer': 1.0, 'fuzzy_ratio': 0, 'accuracy_pct': 0.0,
                    'ref_chars': len(ref), 'hyp_chars': 0, 'note': 'OCR vazio'}
        r = self._n(ref); h = self._n(hyp)
        try:
            w_val = round(wer(r, h), 4); c_val = round(cer(r, h), 4)
        except:
            w_val = c_val = None
        fz = fuzz.ratio(r, h)
        acc = round(max(0, (1 - (c_val or 1)) * 100), 1)
        return {'wer': w_val, 'cer': c_val, 'fuzzy_ratio': fz,
                'accuracy_pct': acc, 'ref_chars': len(ref), 'hyp_chars': len(hyp)}

    def coverage(self, m):
        s = m['summary']
        total = s['total_nodes']; filled = s.get('nodes_with_text', total)
        return {'nodes_total': total, 'nodes_with_text': filled,
                'coverage_pct': round(filled / max(1, total) * 100, 1),
                'connectors': s['total_connectors'], 'phases': s['total_phases'],
                'lanes': s['total_lanes'], 'conf': s['extraction_confidence'],
                'region_ocr': s.get('region_ocr_nodes', 0),
                'has_gt': s['has_native_text']}

    def diff_html(self, ref, hyp):
        d = difflib.HtmlDiff(wrapcolumn=80)
        return d.make_file(ref.splitlines(), hyp.splitlines(), 'Ground Truth', 'SuperOCR v4')


comparator = Comparator()


# ══════════════════════════════════════════════════════════════
# ORQUESTRADOR
# ══════════════════════════════════════════════════════════════
def process_file(path, out_root):
    out_dir = out_root / Path(path).stem
    out_dir.mkdir(parents=True, exist_ok=True)
    result = {'file': Path(path).name, 'status': 'ok', 'outputs': {}, 'manifests': [], 'error': None}
    try:
        doc = ingester.load(path)
        print(f'  [S1] {Path(path).name} -> {doc["type"]} ({len(doc["pages"])} pag)')
        all_manifests = []
        for page in doc['pages']:
            p_idx = page['index']
            p_dir = out_dir / f'page_{p_idx:03d}'
            p_dir.mkdir(exist_ok=True)
            orig_img = page['image']

            # S2: melhor pré-processamento
            best_name, proc_img = preprocessor.best_for_ocr(orig_img)

            # S3: OCR global (Tess + EasyOCR)
            all_ocr = multi_ocr.extract_all(proc_img)
            fused = multi_ocr.fuse(all_ocr)
            ocr_text = multi_ocr.best_text(all_ocr)
            stats_df = multi_ocr.engine_stats(all_ocr)
            stats_df.to_csv(p_dir / 'ocr_stats.csv', index=False)

            # S4: análise estrutural
            struct = struct_analyzer.analyze_page(page, str(path), doc['type'])

            # S4b: manifesto inicial
            m = manifest_builder.build(doc, page, struct, fused, ocr_text)

            # S5: pós-processamento + RegionOCR (apenas para imagens)
            m = pp.finalize(m, fused, orig_img=orig_img if doc['type'] == 'image' else None)

            # S6: exportar
            outs = exporter.save_all(m, p_dir, orig_img=orig_img, proc_img=proc_img,
                                     df_model=struct.get('docflow_model'))
            all_manifests.append(m)
            result['outputs'][f'page_{p_idx}'] = outs
            s = m['summary']
            region_info = f' region={s.get("region_ocr_nodes", 0)}nós' if doc['type'] == 'image' else ''
            print(f'    pag {p_idx}: {m["document_class"]} | '
                  f'nos={s["total_nodes"]} conn={s["total_connectors"]} '
                  f'fases={s["total_phases"]} raias={s["total_lanes"]} '
                  f'conf={s["extraction_confidence"]}%{region_info} prep={best_name}')
        result['manifests'] = all_manifests
        consolidated = {'file': Path(path).name, 'type': doc['type'],
                        'total_pages': len(doc['pages']), 'pages': all_manifests}
        with open(out_dir / 'manifest_completo.json', 'w', encoding='utf-8') as f:
            json.dump(consolidated, f, ensure_ascii=False, indent=2, cls=NumpyEncoder)
    except Exception as e:
        import traceback
        result['status'] = 'error'
        result['error'] = traceback.format_exc()
        print(f'  [ERRO] {Path(path).name}: {e}')
    return result


# ══════════════════════════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════════════════════════
if __name__ == '__main__':
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else Path('mari2')
    out_root = Path(CONFIG['output_dir']) / folder.name
    out_root.mkdir(parents=True, exist_ok=True)

    exts = {'.png', '.jpg', '.jpeg', '.pptx', '.pdf', '.docx', '.bmp', '.tiff'}
    files = sorted([f for f in folder.iterdir() if f.is_file() and f.suffix.lower() in exts])

    print(f'\n[SuperOCR v4] {len(files)} arquivo(s) em {folder.name}/')
    print(f'  DPI={CONFIG["dpi"]} | EasyOCR={"OK" if EASY_OK else "OFF"} | '
          f'ESRGAN={"OK" if ESRGAN_OK else "LANCZOS"} | RegionOCR=ON')
    print(f'  Output: {out_root}')
    print('-' * 60)

    resultados = []
    for f in files:
        print(f'\n>> {f.name}')
        r = process_file(f, out_root)
        resultados.append(r)

    ok = sum(1 for r in resultados if r['status'] == 'ok')
    print(f'\n[SuperOCR v4] {ok}/{len(resultados)} OK')

    # ── COMPARADOR FINAL ────────────────────────────────────
    print('\n' + '=' * 60)
    print('COMPARADOR FINAL — SuperOCR v4')
    print('=' * 60)

    rows = []
    for r in resultados:
        for m in r.get('manifests', []):
            ref = m.get('native_text', '') or ''
            hyp = m.get('full_text', '') or ''
            mode = m.get('extraction_mode', 'ocr')
            mt = comparator.metrics(ref, hyp, mode=mode)
            cv = comparator.coverage(m)
            rows.append({
                'arquivo': r['file'],
                'tipo': m['document_class'],
                'acuracia%': mt.get('accuracy_pct'),
                'CER': mt.get('cer'),
                'WER': mt.get('wer'),
                'fuzzy': mt.get('fuzzy_ratio'),
                'conf_ocr%': cv['conf'],
                'region_nos': cv.get('region_ocr', 0),
                'nos': cv['nodes_total'],
                'fases': cv['phases'],
                'raias': cv['lanes'],
                'conectores': cv['connectors'],
                'tem_GT': cv['has_gt'],
            })

    df = pd.DataFrame(rows)
    if not df.empty:
        pd.set_option('display.max_colwidth', 38)
        pd.set_option('display.float_format', '{:.3f}'.format)
        pd.set_option('display.width', 240)
        print(df.to_string(index=False))
        csv_p = out_root / 'metricas_v4.csv'
        df.to_csv(csv_p, index=False)
        print(f'\n[OK] metricas_v4.csv: {csv_p}')

    for r in resultados:
        for m in r.get('manifests', []):
            ref = m.get('native_text', '') or ''
            hyp = m.get('full_text', '') or ''
            if ref.strip() and hyp.strip():
                html = comparator.diff_html(ref, hyp)
                hp = out_root / Path(r['file']).stem / f'page_{m["page_index"]:03d}' / 'diff_gt_vs_ocr.html'
                hp.parent.mkdir(parents=True, exist_ok=True)
                hp.write_text(html, encoding='utf-8')

    print('\n[CONCLUIDO] SuperOCR v4')
    print(f'Outputs em: {CONFIG["output_dir"]}/{folder.name}/')
    print('Cada pasta contem:')
    print('  replication_manifest.json  (v2.0, ocr_source=region_ocr nos nodes enriquecidos)')
    print('  reconstruction_prompt.md')
    print('  extracted_text.txt / structured.md')
    print('  original.png / preprocessed.png')
    print('  page_001.svg / reconstructed.docx / extracted.pdf')
    print('  diff_gt_vs_ocr.html / ocr_stats.csv')
