"""
RG 2.0 — Processos Editaveis como shapes nativas em PowerPoint
Slide 1 : Processo Comercial  (Swim Lane  7 lanes x 4 fases)
Slide 2 : Organograma         (HEAD → 3 pilares → sub-papeis)
Slide 3 : Processo Operacional (fluxo vertical completo)
Saida   : Desktop/RG2_Processos_Editaveis.pptx
"""

from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_AUTO_SHAPE_TYPE, MSO_CONNECTOR_TYPE
from pptx.oxml.ns import qn
from lxml import etree
import os, sys

# ── CORES ─────────────────────────────────────────────────────────────────────
def C(h):
    h = h.lstrip('#')
    return RGBColor(int(h[0:2],16), int(h[2:4],16), int(h[4:6],16))

OR   = C('E87228');  OR_L  = C('FEF0E6')
GR   = C('2E7D32');  GR2   = C('5CB85C');  GR_L  = C('E8F5E9')
BL   = C('1B3A6B');  BL_L  = C('E3EAF6')
PU   = C('7B3FA0');  PU_L  = C('F3EAF9')
RD   = C('C62828');  RD_L  = C('FFCCCC')
YL   = C('F9E79F');  YL_D  = C('B8860B')
AM   = C('FF8F00');  AM_L  = C('FFF3E0')
WH   = C('FFFFFF');  BK    = C('1A1A1A')
MG   = C('555555');  SL    = C('CCCCCC')
LG   = C('F5F5F5')

# ── APRESENTACAO  (26 x 14.625 polegadas — 16:9 duplo) ────────────────────────
SW, SH = 26.0, 14.625
prs = Presentation()
prs.slide_width  = Inches(SW)
prs.slide_height = Inches(SH)

def I(v): return Inches(v)

def new_slide():
    layout = prs.slide_layouts[6]
    s = prs.slides.add_slide(layout)
    for ph in list(s.placeholders):
        ph._element.getparent().remove(ph._element)
    # fundo branco
    bg = s.shapes.add_shape(1, I(0), I(0), I(SW), I(SH))
    bg.fill.solid(); bg.fill.fore_color.rgb = WH
    bg.line.fill.background()
    return s


# ── HELPERS ───────────────────────────────────────────────────────────────────

def _set_txt(tf, lines, size=Pt(8.5), color=BK, bold=False,
             align=PP_ALIGN.CENTER, italic=False):
    """Preenche um text_frame com lista de (text, opts) ou string simples."""
    tf.word_wrap = True
    tf.margin_left  = I(0.04)
    tf.margin_right = I(0.04)
    tf.margin_top   = I(0.03)
    tf.margin_bottom= I(0.03)
    if isinstance(lines, str):
        lines = [(lines, {})]
    for i, item in enumerate(lines):
        txt_str, opts = (item if isinstance(item, tuple) else (item, {}))
        p = tf.paragraphs[i] if i < len(tf.paragraphs) else tf.add_paragraph()
        p.alignment = opts.get('align', align)
        for run in list(p.runs):
            run._r.getparent().remove(run._r)
        r = p.add_run()
        r.text = txt_str
        r.font.size   = opts.get('size', size)
        r.font.bold   = opts.get('bold', bold)
        r.font.italic = opts.get('italic', italic)
        r.font.color.rgb = opts.get('color', color)


def proc_box(s, cx, cy, w, h, text, fill=WH, border=MG,
             lw=Pt(1.1), size=Pt(8.5), color=BK, bold=False):
    """Caixa de processo — rounded rectangle."""
    shape = s.shapes.add_shape(
        MSO_AUTO_SHAPE_TYPE.ROUNDED_RECTANGLE,
        I(cx-w/2), I(cy-h/2), I(w), I(h))
    shape.adjustments[0] = 0.06
    shape.fill.solid(); shape.fill.fore_color.rgb = fill
    shape.line.color.rgb = border; shape.line.width = lw
    _set_txt(shape.text_frame, text, size, color, bold)
    return shape


def decision(s, cx, cy, w, h, text, fill=YL, border=YL_D,
             lw=Pt(1.1), size=Pt(8), color=BK):
    """Losango de decisao."""
    shape = s.shapes.add_shape(
        MSO_AUTO_SHAPE_TYPE.DIAMOND,
        I(cx-w/2), I(cy-h/2), I(w), I(h))
    shape.fill.solid(); shape.fill.fore_color.rgb = fill
    shape.line.color.rgb = border; shape.line.width = lw
    _set_txt(shape.text_frame, text, size, color, bold=True)
    return shape


def bg(s, x, y, w, h, fill, border=None, lw=Pt(0)):
    shape = s.shapes.add_shape(1, I(x), I(y), I(w), I(h))
    shape.fill.solid(); shape.fill.fore_color.rgb = fill
    if border:
        shape.line.color.rgb = border; shape.line.width = lw
    else:
        shape.line.fill.background()
    return shape


def lbl(s, x, y, w, h, text, size=Pt(8), color=BK, bold=False,
        align=PP_ALIGN.CENTER, italic=False, vert=False):
    """Text box simples."""
    shape = s.shapes.add_textbox(I(x), I(y), I(w), I(h))
    tf = shape.text_frame
    tf.word_wrap = True
    if vert:
        txBody = tf._txBody
        bodyPr = txBody.find(qn('a:bodyPr'))
        if bodyPr is None:
            bodyPr = etree.SubElement(txBody, qn('a:bodyPr'))
        bodyPr.set('vert', 'vert270')
    _set_txt(tf, text, size, color, bold, align, italic)
    return shape


def arrow(s, x1, y1, x2, y2, col='333333', lw=1.3, dashed=False):
    """Conector com ponta de seta no destino."""
    try:
        conn = s.shapes.add_connector(
            MSO_CONNECTOR_TYPE.STRAIGHT,
            I(x1), I(y1), I(x2), I(y2))
        spPr = conn._element.find(qn('p:spPr'))
        if spPr is None: return conn
        ln = spPr.find(qn('a:ln'))
        if ln is None:
            ln = etree.SubElement(spPr, qn('a:ln'))
        ln.set('w', str(int(lw * 12700)))
        if dashed:
            prstDash = ln.find(qn('a:prstDash'))
            if prstDash is None:
                prstDash = etree.SubElement(ln, qn('a:prstDash'))
            prstDash.set('val', 'dash')
        sf = ln.find(qn('a:solidFill'))
        if sf is None: sf = etree.SubElement(ln, qn('a:solidFill'))
        sc = sf.find(qn('a:srgbClr'))
        if sc is None: sc = etree.SubElement(sf, qn('a:srgbClr'))
        sc.set('val', col.lstrip('#'))
        te = ln.find(qn('a:tailEnd'))
        if te is None: te = etree.SubElement(ln, qn('a:tailEnd'))
        te.set('type', 'arrow'); te.set('w', 'med'); te.set('len', 'med')
    except Exception as e:
        print(f'  [warn] arrow: {e}')
    return conn


def line_h(s, x1, y, x2, col='BBBBBB', lw=0.8):
    """Linha horizontal sem seta."""
    try:
        conn = s.shapes.add_connector(
            MSO_CONNECTOR_TYPE.STRAIGHT,
            I(x1), I(y), I(x2), I(y))
        spPr = conn._element.find(qn('p:spPr'))
        ln = spPr.find(qn('a:ln'))
        if ln is None: ln = etree.SubElement(spPr, qn('a:ln'))
        ln.set('w', str(int(lw * 12700)))
        sf = ln.find(qn('a:solidFill'))
        if sf is None: sf = etree.SubElement(ln, qn('a:solidFill'))
        sc = sf.find(qn('a:srgbClr'))
        if sc is None: sc = etree.SubElement(sf, qn('a:srgbClr'))
        sc.set('val', col)
    except: pass


def chevron_hdr(s, x, y, w, h, text, fill, notch=True, size=Pt(10.5)):
    t = MSO_AUTO_SHAPE_TYPE.CHEVRON if notch else MSO_AUTO_SHAPE_TYPE.PENTAGON
    shape = s.shapes.add_shape(t, I(x), I(y), I(w), I(h))
    shape.fill.solid(); shape.fill.fore_color.rgb = fill
    shape.line.fill.background()
    _set_txt(shape.text_frame, text, size, WH, bold=True)
    return shape


# ════════════════════════════════════════════════════════════════════════════════
# SLIDE 1 — SWIM LANE: PROCESSO COMERCIAL RG 2.0
# ════════════════════════════════════════════════════════════════════════════════
s1 = new_slide()

# ── COORDENADAS BASE ──────────────────────────────────────────────────────────
LBL_W = 1.55       # largura coluna de labels
CONT_W = SW - LBL_W - 0.25   # = 24.2"
# Fases (proporções originais: 17 / 50 / 14 / 19)
F1x0 = LBL_W;              F1x1 = LBL_W + CONT_W*0.17   # 1.55 → 5.66
F2x0 = F1x1;               F2x1 = LBL_W + CONT_W*0.67   # 5.66 → 17.79
F3x0 = F2x1;               F3x1 = LBL_W + CONT_W*0.81   # 17.79 → 21.18
F4x0 = F3x1;               F4x1 = LBL_W + CONT_W        # 21.18 → 25.75

F1cx = (F1x0+F1x1)/2;  F2cx = (F2x0+F2x1)/2
F3cx = (F3x0+F3x1)/2;  F4cx = (F4x0+F4x1)/2

TITLE_H = 0.65; PHASE_H = 0.88
lane_starts_at = TITLE_H + PHASE_H   # = 1.53"

# Alturas de cada lane
LH = [1.55, 1.85, 2.60, 1.80, 1.65, 1.65, 1.70]
LNAMES = ['COMERCIAL\nRG', 'KEY ACCOUNT\nNACIONAL',
          'KEY ACCOUNT\nREGIONAL', 'IC',
          'FORNECEDOR', 'REDE\n*SEM ACESSO\nAO HUBSPOT',
          'OUTRAS\nAREAS MOB']
LCOLORS = [OR, GR2, GR2, OR, MG, RD, PU]

lane_tops = []; y = lane_starts_at
for h in LH:
    lane_tops.append(y); y += h
lane_bots = [lane_tops[i]+LH[i] for i in range(7)]
lane_mids = [(lane_tops[i]+lane_bots[i])/2 for i in range(7)]
TOTAL_BOT = lane_bots[-1]

# ── TÍTULO ────────────────────────────────────────────────────────────────────
bg(s1, 0, 0, SW, TITLE_H, BL)
lbl(s1, 0.3, 0.07, SW-0.4, TITLE_H-0.1,
    'RG 2.0 — Processo Comercial  (Proposta Simplificada)',
    size=Pt(22), color=WH, bold=True)

# ── PHASE CHEVRONS ────────────────────────────────────────────────────────────
PY = TITLE_H  # topo dos chevrons
chevron_hdr(s1, F1x0, PY, F1x1-F1x0+0.45, PHASE_H,
            'FASE 1\nPREPARACAO', OR, notch=False, size=Pt(10))
chevron_hdr(s1, F2x0, PY, F2x1-F2x0+0.45, PHASE_H,
            'FASE 2 — PROSPECCAO', GR2, notch=True, size=Pt(12))
chevron_hdr(s1, F3x0, PY, F3x1-F3x0+0.45, PHASE_H,
            'FASE 3\nFECHAMENTO', GR, notch=True, size=Pt(10))
chevron_hdr(s1, F4x0, PY, F4x1-F4x0, PHASE_H,
            'FASE 4\nINTEGRACAO', PU, notch=True, size=Pt(10))

# ── LANE BACKGROUNDS + LABELS ─────────────────────────────────────────────────
for i in range(7):
    fill_c = C('F9F9F9') if i%2==0 else WH
    bg(s1, LBL_W, lane_tops[i], CONT_W, LH[i], fill_c)
    # label bg
    bg(s1, 0, lane_tops[i], LBL_W, LH[i], LG)
    # color stripe
    bg(s1, 0, lane_tops[i], 0.18, LH[i], LCOLORS[i])
    # label text (vertical)
    lbl(s1, 0.22, lane_tops[i], LBL_W-0.22, LH[i],
        LNAMES[i], size=Pt(8.5), color=LCOLORS[i], bold=True,
        align=PP_ALIGN.CENTER, vert=True)
    # separator
    line_h(s1, 0, lane_tops[i], SW, col='CCCCCC', lw=0.7)

line_h(s1, 0, TOTAL_BOT, SW, col='999999', lw=1.0)
# Divisores verticais de fase
for x in [F1x1, F2x1, F3x1]:
    arrow_v = s1.shapes.add_connector(
        MSO_CONNECTOR_TYPE.STRAIGHT,
        I(x), I(lane_starts_at), I(x), I(TOTAL_BOT))
    try:
        spPr = arrow_v._element.find(qn('p:spPr'))
        ln = spPr.find(qn('a:ln'))
        if ln is None: ln = etree.SubElement(spPr, qn('a:ln'))
        ln.set('w', str(int(0.6*12700)))
        sf = ln.find(qn('a:solidFill'))
        if sf is None: sf = etree.SubElement(ln, qn('a:solidFill'))
        sc = sf.find(qn('a:srgbClr'))
        if sc is None: sc = etree.SubElement(sf, qn('a:srgbClr'))
        sc.set('val', 'BBBBBB')
        pd = ln.find(qn('a:prstDash'))
        if pd is None: pd = etree.SubElement(ln, qn('a:prstDash'))
        pd.set('val','dash')
    except: pass

# ── BOX STANDARD SIZES ────────────────────────────────────────────────────────
BW, BH = 3.8, 1.05   # standard

# ════════ LANE 0 — COMERCIAL RG ══════════════════════════════════════════════
L0 = lane_mids[0]  # ~2.305

# F1: Head define meta
proc_box(s1, F1cx, L0, BW, BH,
         'Head define meta\npara novos fornecedores',
         fill=C('F5C08A'), border=OR)
# F3: diamond
D3cx, D3cy = F3cx, L0
decision(s1, D3cx, D3cy, 2.2, 1.1, 'Ja tem\nMob Control?',
         fill=C('C5E8C5'), border=GR)
# SIM label + arrow → F4
lbl(s1, D3cx+1.1, D3cy-0.72, 0.9, 0.4, 'SIM', size=Pt(8.5), color=GR, bold=True)
arrow(s1, D3cx+1.1, D3cy, F4x0+0.2, D3cy, col='2E7D32')
# F4: box
proc_box(s1, F4cx, L0, 4.0, BH,
         'Conecta time de Dados\ncom TI da Rede',
         fill=C('D7BDE2'), border=PU)

# Arrow: F4 → REDE F4 (seta descendo)
arrow(s1, F4cx, L0+BH/2, F4cx, lane_tops[5], col='7B3FA0', lw=1.0)

# NAO label + arrow (D3 → OUTRAS AREAS)
lbl(s1, D3cx-1.1-0.7, D3cy+0.55, 0.9, 0.4, 'NAO', size=Pt(8.5), color=RD, bold=True)
arrow(s1, D3cx, D3cy+0.55, D3cx, lane_tops[6], col='C62828', lw=1.0)

# Arrow: HEAD F1 → IC F1 (vertical, triggers IC)
arrow(s1, F1cx, L0+BH/2, F1cx, lane_tops[3], col='E87228', lw=1.0)


# ════════ LANE 1 — KEY ACCOUNT NACIONAL ══════════════════════════════════════
L1 = lane_mids[1]  # ~3.985

# F2: 3 caixas igualmente espaçadas
F2W = F2x1-F2x0  # ~12.13"
s2 = F2W/3.0
k1cx = F2x0 + s2*0.5;  k2cx = F2x0 + s2*1.5;  k3cx = F2x0 + s2*2.5

proc_box(s1, k1cx, L1, BW+0.2, BH,
         'Acessa Lista e\ntrabalha nas oportunidades',
         fill=C('C5E8C5'), border=GR2)
proc_box(s1, k2cx, L1, BW+0.6, BH+0.5,
         'Faz contato com o fornecedor\ne apresenta o projeto\nMETRICAS: % Leads trab. · % S/mov.\n% Suc/Total · % Suc/Trab.',
         fill=C('A3D9A3'), border=GR2)
proc_box(s1, k3cx, L1, BW, BH,
         'Registro de\nnegocio no HubSpot',
         fill=C('B8E0B8'), border=GR)

arrow(s1, k1cx+(BW+0.2)/2, L1, k2cx-(BW+0.6)/2, L1, col='2E7D32')
arrow(s1, k2cx+(BW+0.6)/2, L1, k3cx-BW/2, L1, col='2E7D32')
# KAN registro → down to KAR
arrow(s1, k3cx, L1+BH/2, k3cx, lane_tops[2], col='333333', lw=1.0)


# ════════ LANE 2 — KEY ACCOUNT REGIONAL ═════════════════════════════════════
# 2 sub-linhas dentro de L2
L2t = lane_tops[2]; L2b = lane_bots[2]
L2r1 = L2t + LH[2]*0.32   # y mid linha superior
L2r2 = L2t + LH[2]*0.73   # y mid linha inferior

# Sub-linha 1 (3 elementos em F2)
r2_1cx = F2x0 + s2*0.5;  r2_2cx = F2x0 + s2*1.5;  r2_3cx = F2x0 + s2*2.5

proc_box(s1, r2_1cx, L2r1, BW+0.2, BH,
         'Dedicado ou Compartilhado:\nacessa lista, trabalha oportunidades',
         fill=C('C5E8C5'), border=GR2)
proc_box(s1, r2_2cx, L2r1, BW+0.8, BH+0.3,
         'Faz contato, valida aderencia\ne interesse; Mapeia outras\noportunidades com a REDE',
         fill=C('A3D9A3'), border=GR2)
decision(s1, r2_3cx, L2r1, 2.2, 1.15,
         'Tem negociador\nda rede?',
         fill=C('F9E79F'), border=C('B8860B'))

arrow(s1, r2_1cx+(BW+0.2)/2, L2r1, r2_2cx-(BW+0.8)/2, L2r1, col='2E7D32')
arrow(s1, r2_2cx+(BW+0.8)/2, L2r1, r2_3cx-1.1, L2r1, col='2E7D32')

# Sub-linha 2: SIM → Envia negociador → Registro
lbl(s1, r2_3cx+1.1, L2r1-0.7, 0.9, 0.4, 'SIM', size=Pt(8.5), color=GR, bold=True)
# Arrow SIM: para baixo do diamond → sub-linha 2
arrow(s1, r2_3cx, L2r1+0.575, r2_3cx, L2r2-0.55, col='333333', lw=1.0)

proc_box(s1, r2_3cx, L2r2, BW+0.8, BH+0.2,
         'Envia para negociador\nfazer as negociacoes —\ndisparo e-mail automatico (HubSpot)',
         fill=C('C5E8C5'), border=GR2)

reg_kar_cx = r2_3cx + (BW+0.8)/2 + 0.3 + (BW+0.2)/2
proc_box(s1, reg_kar_cx, L2r2, BW, BH,
         'Registro de\nnegocio no HubSpot',
         fill=C('B8E0B8'), border=GR)

arrow(s1, r2_3cx+(BW+0.8)/2, L2r2, reg_kar_cx-BW/2, L2r2, col='2E7D32')

# NAO label (diamond → continua sem negociador)
lbl(s1, r2_3cx-1.1-0.85, L2r1+0.65, 0.9, 0.4, 'NAO', size=Pt(8.5), color=RD, bold=True)

# Arrow: KAR negociador → REDE (seta desce)
arrow(s1, r2_3cx, L2r1+0.575, r2_3cx, lane_tops[5]+0.1, col='555555', lw=0.9, dashed=True)


# ════════ LANE 3 — IC ════════════════════════════════════════════════════════
L3 = lane_mids[3]

# F1: Atualiza Lista Target
proc_box(s1, F1cx, L3, BW+0.4, BH+0.3,
         'Atualiza lista Target\nseparada — Contas Nacionais\ne Contas Regionais',
         fill=C('F5C08A'), border=OR)
# Arrow IC F1 → IC carga (para direita)
arrow(s1, F1cx+(BW+0.4)/2, L3, F2x0+0.2, L3, col='E87228')

# F2: Carga HubSpot (orange solid — destaque)
carga_cx = F2x0 + (F2x1-F2x0)*0.14
proc_box(s1, carga_cx, L3, BW+0.8, BH+0.3,
         'Carga para Funil HubSpot\nIntegracao automatizada',
         fill=OR, border=C('B85510'), color=WH, bold=True)

# Setas de IC → KAN e KAR (IC alimenta o funil de KAN e KAR)
arrow(s1, carga_cx-0.5, L3-BH/2-0.15, carga_cx-0.5, lane_bots[1]+0.05, col='E87228', lw=1.0)
arrow(s1, carga_cx+0.5, L3-BH/2-0.15, carga_cx+0.5, lane_bots[2]+0.05, col='E87228', lw=1.0)


# ════════ LANE 4 — FORNECEDOR ════════════════════════════════════════════════
L4 = lane_mids[4]

forn_cx = F2x0 + (F2x1-F2x0)*0.42
decision(s1, forn_cx, L4-0.25, 2.2, 1.0,
         'Qualificado?', fill=C('F9E79F'), border=C('B8860B'))

# NAO → Descartado
lbl(s1, forn_cx+1.1+0.05, L4-0.25-0.65, 0.9, 0.4, 'NAO', size=Pt(8.5), color=RD, bold=True)
disc_cy = L4+0.38
arrow(s1, forn_cx, L4-0.25+0.5, forn_cx, disc_cy-0.5, col='C62828')
proc_box(s1, forn_cx, disc_cy, BW, BH-0.2,
         'Descartado no HubSpot',
         fill=C('FFCCCC'), border=RD, color=RD, bold=True)


# ════════ LANE 5 — REDE ══════════════════════════════════════════════════════
L5 = lane_mids[5]

# F2: Negociador recorrencia
neg_cx = F2x0 + (F2x1-F2x0)*0.38
proc_box(s1, neg_cx, L5, BW+1.5, BH+0.2,
         'Negociador: recorrencia semanal\npara retorno dos resultados\n(*processo manual, fora do HubSpot)',
         fill=C('C5E8C5'), border=GR)

# F4: Recebe modelo integracao
proc_box(s1, F4cx, L5, 4.2, BH+0.3,
         'Recebe e aceita modelo de\nIntegracao ou apresenta\nmodelo alternativo',
         fill=C('D7BDE2'), border=PU)


# ════════ LANE 6 — OUTRAS AREAS MOB ══════════════════════════════════════════
L6 = lane_mids[6]

# F3: Aditivo de contrato
adi_cx = F3cx - 0.3
proc_box(s1, adi_cx, L6, BW+0.2, BH,
         'Aditivo de contrato\npara adicao de produto',
         fill=C('C5E8C5'), border=GR)
arrow(s1, adi_cx+(BW+0.2)/2, L6, adi_cx+(BW+0.2)/2+0.6, L6, col='2E7D32')

# Diamond: Tem integracao de dados?
int_cx = adi_cx+(BW+0.2)/2+0.6+1.1
decision(s1, int_cx, L6, 2.2, 1.1, 'Tem\nIntegracao\nde Dados?', fill=YL, border=YL_D)

# SIM → Segue Implantacao
lbl(s1, int_cx+1.1, L6-0.7, 0.9, 0.4, 'SIM', size=Pt(8.5), color=GR, bold=True)
seg_cx = int_cx + 1.1 + 0.3 + (BW-0.2)/2
if seg_cx + (BW-0.2)/2 > SW-0.2:
    seg_cx = SW - 0.2 - (BW-0.2)/2
arrow(s1, int_cx+1.1, L6, seg_cx-(BW-0.2)/2, L6, col='2E7D32')
proc_box(s1, seg_cx, L6, BW-0.2, BH,
         'Segue para\nImplantacao', fill=GR_L, border=GR, bold=True)

# NAO → label
lbl(s1, int_cx-1.1-0.85, L6+0.65, 0.9, 0.4, 'NAO', size=Pt(8.5), color=RD, bold=True)

# ── FOOTER ────────────────────────────────────────────────────────────────────
bg(s1, 0, TOTAL_BOT, SW, SH-TOTAL_BOT, BL)
lbl(s1, 0.3, TOTAL_BOT+0.08, SW-0.4, SH-TOTAL_BOT-0.08,
    'Mob2Con  |  RG 2.0  |  Reuniao Operacional 26/05/2026  |  Processo Comercial — Proposta Simplificada',
    size=Pt(9), color=C('AABBDD'), align=PP_ALIGN.CENTER)

# ── LEGENDA ───────────────────────────────────────────────────────────────────
leg_items = [
    (C('F5C08A'), OR,  'IC / Comercial'),
    (C('C5E8C5'), GR2, 'Key Account — processo'),
    (C('A3D9A3'), GR2, 'Key Account — destaque'),
    (C('B8E0B8'), GR,  'Registro HubSpot'),
    (YL,          YL_D,'Decisao'),
    (C('FFCCCC'), RD,  'Descarte'),
    (C('D7BDE2'), PU,  'Integracao / Setup'),
    (OR,          C('B85510'), 'Carga automatizada'),
]
lx = LBL_W + 0.3
ly_top = TOTAL_BOT + 0.12
for fill_c, border_c, lbl_t in leg_items:
    proc_box(s1, lx+0.22, ly_top+0.18, 0.4, 0.3, '', fill_c, border_c, lw=Pt(0.7))
    lbl(s1, lx+0.5, ly_top+0.05, 2.8, 0.35, lbl_t, size=Pt(8), color=BK, align=PP_ALIGN.LEFT)
    lx += 3.1


# ════════════════════════════════════════════════════════════════════════════════
# SLIDE 2 — ORGANOGRAMA RG 2.0
# ════════════════════════════════════════════════════════════════════════════════
s2s = new_slide()

# Titulo
bg(s2s, 0, 0, SW, 0.9, BL)
lbl(s2s, 0.4, 0.1, SW-0.6, 0.7,
    'ORGANOGRAMA  RG 2.0  —  MOB2CON',
    size=Pt(24), color=WH, bold=True)

CX = SW/2   # center x

def org_box(slide, cx, cy, w, h, title, sub='', fill=BL, fc=WH, bold=True, size=Pt(10)):
    shape = slide.shapes.add_shape(
        MSO_AUTO_SHAPE_TYPE.ROUNDED_RECTANGLE,
        I(cx-w/2), I(cy-h/2), I(w), I(h))
    shape.adjustments[0] = 0.08
    shape.fill.solid(); shape.fill.fore_color.rgb = fill
    shape.line.color.rgb = C('FFFFFF') if fill == BL else fill
    shape.line.width = Pt(1.5)
    tf = shape.text_frame; tf.word_wrap = True
    tf.margin_top=I(0.05); tf.margin_bottom=I(0.05)
    tf.margin_left=I(0.08); tf.margin_right=I(0.08)
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    r = p.add_run(); r.text = title
    r.font.size=size; r.font.bold=bold; r.font.color.rgb=fc
    if sub:
        p2 = tf.add_paragraph(); p2.alignment = PP_ALIGN.CENTER
        r2 = p2.add_run(); r2.text = sub
        r2.font.size=Pt(size.pt-2); r2.font.italic=True; r2.font.color.rgb=fc
    return shape

def conn_org(slide, x1, y1, x2, y2):
    arrow(slide, x1, y1, x2, y2, col='999999', lw=1.5)

# Nível 0: HEAD RG 2.0
H_CX, H_CY = CX, 1.7
org_box(s2s, H_CX, H_CY, 5.5, 1.1,
        'HEAD  RG 2.0',
        sub='Gestao geral · Reuniao Dir. Comercial das redes',
        fill=OR, fc=WH, size=Pt(18))

# Nível 1: 3 pilares
P_CY = 3.5
P_COM = CX - 8.5;  P_IC = CX;  P_OP = CX + 8.5

conn_org(s2s, H_CX, H_CY+0.55, P_COM, P_CY-0.55)
conn_org(s2s, H_CX, H_CY+0.55, P_IC,  P_CY-0.55)
conn_org(s2s, H_CX, H_CY+0.55, P_OP,  P_CY-0.55)

org_box(s2s, P_COM, P_CY, 6.0, 1.0, 'COMERCIAL',
        sub='Prospeccao · Relacionamento · Fechamento', fill=OR, size=Pt(14))
org_box(s2s, P_IC,  P_CY, 6.5, 1.0, 'INTELIGENCIA COMERCIAL (IC)',
        sub='Dados · BI · Lista Target · HubSpot', fill=PU, size=Pt(13))
org_box(s2s, P_OP,  P_CY, 6.0, 1.0, 'OPERACIONAL',
        sub='Execucao · Monitoramento · Reports', fill=GR, size=Pt(14))

# Nível 2 — COMERCIAL
NAC_X = P_COM-1.8;  REG_X = P_COM+1.8
COM_CY2 = 5.2

conn_org(s2s, P_COM, P_CY+0.5, NAC_X, COM_CY2-0.5)
conn_org(s2s, P_COM, P_CY+0.5, REG_X, COM_CY2-0.5)

org_box(s2s, NAC_X, COM_CY2, 3.0, 1.1,
        'GESTOR GRANDES CONTAS\n(Nacional)',
        sub='Dono do numero · 80% faturamento', fill=OR_L, fc=OR, size=Pt(10))
org_box(s2s, REG_X, COM_CY2, 3.0, 1.1,
        'KEY ACCOUNT REGIONAL',
        sub='Dedicado ou Compartilhado · HubSpot [OK]', fill=OR_L, fc=OR, size=Pt(10))

# Sub-sub: Ded / Comp
DED_X = REG_X-1.2;  COMP_X = REG_X+1.2
SUB_CY = 6.8
conn_org(s2s, REG_X, COM_CY2+0.55, DED_X, SUB_CY-0.4)
conn_org(s2s, REG_X, COM_CY2+0.55, COMP_X, SUB_CY-0.4)
org_box(s2s, DED_X, SUB_CY, 2.2, 0.75, 'Dedicado',
        sub='Grandes carteiras (WBS, BRF)', fill=WH, fc=OR, size=Pt(9))
org_box(s2s, COMP_X, SUB_CY, 2.2, 0.75, 'Compartilhado',
        sub='Multiplas redes menores', fill=WH, fc=OR, size=Pt(9))

# Nível 2 — IC
IC_CY2 = 5.2
conn_org(s2s, P_IC, P_CY+0.5, P_IC, IC_CY2-0.5)
org_box(s2s, P_IC, IC_CY2, 5.5, 1.1,
        'COORDENADOR IBI — Mariliana',
        sub='Gera Lista Target · Controla BI Comercial · Carga HubSpot',
        fill=PU_L, fc=PU, size=Pt(11))

# Gap IBI
gap1_cy = 6.8
conn_org(s2s, P_IC, IC_CY2+0.55, P_IC, gap1_cy-0.35)
org_box(s2s, P_IC, gap1_cy, 5.8, 0.65,
        '[VAGO]  Alocacao Nacional x Regional sem responsavel',
        fill=C('FFF9E6'), fc=C('B8860B'), bold=True, size=Pt(10))

gap2_cy = 7.7
conn_org(s2s, P_IC, gap1_cy+0.325, P_IC, gap2_cy-0.35)
org_box(s2s, P_IC, gap2_cy, 5.8, 0.65,
        '[A CRIAR]  Rituais de negociacao + KPIs — nao existem',
        fill=RD_L, fc=RD, bold=True, size=Pt(10))

# Nível 2 — OPERACIONAL (3 sub-módulos)
GP_X = P_OP-3.8;  SIS_X = P_OP;  REP_X = P_OP+3.8
OP_CY2 = 5.2

conn_org(s2s, P_OP, P_CY+0.5, GP_X,  OP_CY2-0.5)
conn_org(s2s, P_OP, P_CY+0.5, SIS_X, OP_CY2-0.5)
conn_org(s2s, P_OP, P_CY+0.5, REP_X, OP_CY2-0.5)

org_box(s2s, GP_X, OP_CY2, 3.5, 1.15,
        'GESTAO DE PROMOTORES',
        sub='Horas entregues vs. vendidas\nTreina MobConnect · Abatimentos',
        fill=GR_L, fc=GR, size=Pt(10))
org_box(s2s, SIS_X, OP_CY2, 3.5, 1.15,
        'SISTEMATICA',
        sub='Verba ÷ R$45 = Horas disp.\nSetup inicial · Ajustes especiais\n[GAP] Calculo em planilha manual',
        fill=GR_L, fc=GR, size=Pt(10))
org_box(s2s, REP_X, OP_CY2, 3.5, 1.15,
        'REPORTS',
        sub='Prestacao de Contas (Rede + Forn.)\nFinanceiro: 4 apuracoes mensais',
        fill=GR_L, fc=GR, size=Pt(10))

# Central de Analise (gap critico)
ca_cy = 6.8
conn_org(s2s, REP_X, OP_CY2+0.575, REP_X, ca_cy-0.35)
org_box(s2s, REP_X, ca_cy, 3.8, 0.65,
        '[A CONTRATAR]  Central de Analise — Radar / Piloto',
        fill=RD_L, fc=RD, bold=True, size=Pt(10))

# Legenda
bg(s2s, 0, SH-1.0, SW, 1.0, BL)
for i, (fc_c, fc_t, txt_t) in enumerate([
    (OR,    WH,             'Comercial / Lideranca'),
    (PU,    WH,             'Inteligencia Comercial'),
    (GR,    WH,             'Operacional'),
    (C('FFF9E6'), C('B8860B'), '[VAGO] Papel sem responsavel'),
    (RD_L,  RD,             '[A CRIAR / CONTRATAR] Critico'),
]):
    lx_leg = 0.5 + i * 5.1
    proc_box(s2s, lx_leg+0.35, SH-0.65, 0.55, 0.35, '', fc_c, C('AAAAAA'), lw=Pt(0.7))
    lbl(s2s, lx_leg+0.7, SH-0.75, 4.2, 0.45, txt_t, size=Pt(9), color=WH, align=PP_ALIGN.LEFT)


# ════════════════════════════════════════════════════════════════════════════════
# SLIDE 3 — PROCESSO OPERACIONAL (fluxo vertical)
# ════════════════════════════════════════════════════════════════════════════════
s3 = new_slide()

bg(s3, 0, 0, SW, 0.9, GR)
lbl(s3, 0.4, 0.1, SW-0.6, 0.7,
    'PROCESSO OPERACIONAL RG 2.0  —  Fluxo Completo',
    size=Pt(22), color=WH, bold=True)

# Layout: 3 colunas principais + fluxo central
COL_L = 4.5    # coluna esquerda  (cx)
COL_C = 13.0   # coluna central
COL_R = 21.5   # coluna direita

# Definir blocos verticais
OP_BOXES = [
    # (cx, cy, w, h, texto, fill, border, label_top)
    (COL_C, 1.95, 10.0, 1.0,
     'ENTRADA: Comercial fecha negociacao no HubSpot\nFornecedor + Verba + Produto/Escopo + Servicos extras',
     OR_L, OR, 'ENTRADA DO PROCESSO'),

    (COL_C, 3.45, 10.0, 1.8,
     'SISTEMATICA recebe dados do fechamento\nCalcula: Verba ÷ R$ 45  =  Horas Disponiveis\n[GAP CRITICO] Calculo hoje em planilha separada — nao automatizado',
     GR_L, GR, 'SISTEMATICA'),

    (COL_C, 5.65, 10.0, 1.0,
     'MOBCONNECT — Atividades parametrizadas\nQuem atende + Quais lojas + Quais fornecedores',
     BL_L, BL, 'MOBCONNECT'),

    (COL_C, 7.15, 10.0, 1.0,
     'PROMOTOR executa atividades em campo\nDados capturados via MobControl (integracao rede-MOB)',
     GR_L, GR2, 'EXECUCAO EM CAMPO'),
]

for (cx, cy, w, h, text, fill_c, border_c, hdr) in OP_BOXES:
    lbl(s3, cx-w/2, cy-h/2-0.38, w, 0.36, hdr, size=Pt(10), color=border_c, bold=True)
    proc_box(s3, cx, cy, w, h, text, fill=fill_c, border=border_c, size=Pt(9.5))
    # seta para proximo
    if cy < 7.15:
        next_cy = [3.45, 5.65, 7.15, 8.5][OP_BOXES.index((cx,cy,w,h,text,fill_c,border_c,hdr))+1] if OP_BOXES.index((cx,cy,w,h,text,fill_c,border_c,hdr)) < len(OP_BOXES)-1 else None

# Arrows entre blocos principais
arrow(s3, COL_C, 1.95+0.5,  COL_C, 3.45-0.9, col='333333')
arrow(s3, COL_C, 3.45+0.9,  COL_C, 5.65-0.5, col='333333')
arrow(s3, COL_C, 5.65+0.5,  COL_C, 7.15-0.5, col='333333')
arrow(s3, COL_C, 7.15+0.5,  COL_C, 8.3,       col='333333')

# 3 CENARIOS (lado a lado)
lbl(s3, 2.5, 8.3, 21.0, 0.4, 'MONITORAMENTO — Horas Entregues vs. Horas Vendidas',
    size=Pt(12), color=PU, bold=True)

for i, (c_cx, title, body, cor) in enumerate([
    (6.0, 'CENARIO A\nEntregues > Vendidas',
     'Causa: desconto excessivo na negociacao (COMERCIAL)\nAcao: verificar horas ideais · Comercial renegocia',
     OR),
    (13.0, 'CENARIO B\nEntregues < Vendidas (Pontual)',
     'Causa: absenteismo isolado · [SEM ALERTA AUTOMATICO]\nAcao: reposicao emergencial · criar KPI de alerta',
     RD),
    (20.0, 'CENARIO C\nEntregues < Vendidas (Recorrente)',
     'Causa: problema estrutural de equipe\nAcao: revisao da equipe + escalacao para Head RG',
     C('FF8F00')),
]):
    proc_box(s3, c_cx, 9.25, 5.8, 1.7, f'{title}\n{body}',
             fill=C('F8F8F8'), border=cor, size=Pt(9), bold=False)
    # header color
    bg(s3, c_cx-2.9, 9.25-0.85, 5.8, 0.55, cor)
    lbl(s3, c_cx-2.9, 9.25-0.85, 5.8, 0.55,
        title.split('\n')[0], size=Pt(10), color=WH, bold=True)

arrow(s3, COL_C, 8.3, 6.0,  8.4, col='333333')
arrow(s3, COL_C, 8.3, 13.0, 8.4, col='333333')
arrow(s3, COL_C, 8.3, 20.0, 8.4, col='333333')

# Apos cenários: KPI, Central, Prestacao, Financeiro
next_blocks = [
    (COL_C, 11.4, 10.0, 0.9,
     'KPI SEMANAL para Head RG: redes abaixo + acoes + mudancas sistematica + horas/absenteismo',
     BL_L, BL, 'KPI SEMANAL — HEAD RG'),
    (COL_C, 12.85, 10.0, 1.0,
     'CENTRAL DE ANALISE (Radar/Piloto)  [A CONTRATAR]\nN1: Rede  →  N2: Lojas  →  N3: Fornecedor  →  N4: Forn. x Lojas\nDiario → Semanal → Mensal',
     PU_L, PU, 'CENTRAL DE ANALISE'),
    (COL_C, 14.1-0.5, 10.0, 0.8,
     'PRESTACAO DE CONTAS: Rede (geral + loja + forn.) + Fornecedores (reuniao grandes / book auto pequenos)',
     OR_L, OR, 'PRESTACAO DE CONTAS'),
]

# Seta do ultimo cenario para KPI
arrow(s3, COL_C, 9.25+1.7/2+0.1, COL_C, 11.4-0.45, col='333333')

for (cx, cy, w, h, text, fill_c, border_c, hdr) in next_blocks:
    lbl(s3, cx-w/2, cy-h/2-0.38, w, 0.36, hdr, size=Pt(10), color=border_c, bold=True)
    proc_box(s3, cx, cy, w, h, text, fill=fill_c, border=border_c, size=Pt(9))

arrow(s3, COL_C, 11.4+0.45, COL_C, 12.85-0.5, col='333333')
arrow(s3, COL_C, 12.85+0.5, COL_C, 14.1-0.5-0.4, col='333333')

# Footer
bg(s3, 0, SH-0.45, SW, 0.45, BL)
lbl(s3, 0.3, SH-0.4, SW-0.4, 0.38,
    'Mob2Con  |  RG 2.0  |  Reuniao Operacional 26/05/2026  |  Processo Operacional Completo',
    size=Pt(9), color=C('AABBDD'), align=PP_ALIGN.CENTER)


# ── SALVAR ────────────────────────────────────────────────────────────────────
desk = os.path.join(os.path.expanduser('~'), 'Desktop')
out  = os.path.join(desk, 'RG2_Processos_Editaveis.pptx')
prs.save(out)
print(f'[OK] Salvo: {out}')
print(f'     Slides: {len(prs.slides)}')
