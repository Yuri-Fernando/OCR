"""
RG 2.0 — Apresentacao Completa  (40 slides)
Mob2Con  |  Reuniao Operacional  26/05/2026
Participantes: Marcelo, Mariliana, Wayand

Blocos:
  A (1-5):   Abertura
  B (6-9):   Estrutura Organizacional
  C (10):    Mapa Mental
  D (11-19): Processo Comercial
  E (20-33): Processo Operacional
  F (34-35): Papeis e Responsabilidades
  G (36):    Ferramentas
  H (37):    Gargalos
  I (38):    Proximas Acoes
  J (39-40): Metricas e Encerramento

Requer: python-pptx
Saida:  RG2_Apresentacao_Completa.pptx
"""

from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt
import os
import copy

# ── DIMENSOES (widescreen 16:9) ────────────────────────────────────────────────
SW  = Inches(13.33)
SH  = Inches(7.5)

# ── PALETA ────────────────────────────────────────────────────────────────────
def rgb(hex_str):
    h = hex_str.lstrip('#')
    return RGBColor(int(h[0:2],16), int(h[2:4],16), int(h[4:6],16))

C_DARK   = rgb('#1B3A6B')
C_BLUE   = rgb('#2D6BB8')
C_ORANGE = rgb('#E87228')
C_GREEN  = rgb('#2E7D32')
C_GREEN2 = rgb('#5CB85C')
C_PURPLE = rgb('#7B3FA0')
C_RED    = rgb('#C62828')
C_YELLOW = rgb('#F9E79F')
C_WHITE  = rgb('#FFFFFF')
C_LIGHT  = rgb('#F5F5F5')
C_GRAY   = rgb('#666666')
C_OR_L   = rgb('#FEF0E6')
C_GR_L   = rgb('#E8F5E9')
C_PU_L   = rgb('#F3EAF9')
C_BL_L   = rgb('#E3EAF6')
C_RD_L   = rgb('#FFCCCC')
C_YL_L   = rgb('#FFF9E6')

# ── HELPERS ───────────────────────────────────────────────────────────────────
def new_slide(prs, layout_idx=6):
    layout = prs.slide_layouts[layout_idx]
    slide = prs.slides.add_slide(layout)
    for ph in slide.placeholders:
        sp = ph._element
        sp.getparent().remove(sp)
    return slide

def add_rect(slide, left, top, width, height,
             fill=None, line_color=None, line_width=Pt(0)):
    from pptx.util import Emu
    shape = slide.shapes.add_shape(1, left, top, width, height)
    shape.line.width = line_width
    if fill:
        shape.fill.solid()
        shape.fill.fore_color.rgb = fill
    else:
        shape.fill.background()
    if line_color:
        shape.line.color.rgb = line_color
        if line_width == Pt(0):
            shape.line.width = Pt(1)
    else:
        shape.line.fill.background()
    return shape

def add_text(slide, text, left, top, width, height,
             font_size=Pt(14), font_color=None, bold=False,
             italic=False, align=PP_ALIGN.LEFT,
             fill=None, line_color=None, v_anchor=None):
    from pptx.enum.text import MSO_ANCHOR
    shape = slide.shapes.add_textbox(left, top, width, height)
    if fill:
        shape.fill.solid()
        shape.fill.fore_color.rgb = fill
    tf = shape.text_frame
    tf.word_wrap = True
    if v_anchor:
        tf.vertical_anchor = v_anchor
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.size = font_size
    run.font.bold = bold
    run.font.italic = italic
    if font_color:
        run.font.color.rgb = font_color
    return shape

def add_multiline(slide, lines, left, top, width, height,
                  font_size=Pt(13), font_color=None, bold=False,
                  align=PP_ALIGN.LEFT, fill=None, line_spacing=None):
    from pptx.oxml.ns import qn
    from lxml import etree
    shape = slide.shapes.add_textbox(left, top, width, height)
    if fill:
        shape.fill.solid()
        shape.fill.fore_color.rgb = fill
    tf = shape.text_frame
    tf.word_wrap = True
    for i, (txt, opts) in enumerate(lines):
        if i == 0:
            p = tf.paragraphs[0]
        else:
            p = tf.add_paragraph()
        p.alignment = align
        if line_spacing:
            p.line_spacing = line_spacing
        run = p.add_run()
        run.text = txt
        fs = opts.get('size', font_size)
        run.font.size = fs
        run.font.bold = opts.get('bold', bold)
        run.font.italic = opts.get('italic', False)
        fc = opts.get('color', font_color)
        if fc:
            run.font.color.rgb = fc
    return shape

def header_bar(slide, title, subtitle=None, bg=None):
    bg_c = bg or C_DARK
    add_rect(slide, Inches(0), Inches(0), SW, Inches(1.2), fill=bg_c)
    add_text(slide, title,
             Inches(0.4), Inches(0.1), Inches(12.5), Inches(0.7),
             font_size=Pt(28), font_color=C_WHITE, bold=True,
             align=PP_ALIGN.LEFT)
    if subtitle:
        add_text(slide, subtitle,
                 Inches(0.4), Inches(0.8), Inches(12.5), Inches(0.35),
                 font_size=Pt(13), font_color=rgb('#AABBDD'),
                 italic=True, align=PP_ALIGN.LEFT)

def slide_bg(slide, color=None):
    c = color or C_LIGHT
    bg = add_rect(slide, Inches(0), Inches(0), SW, SH, fill=c)
    bg.zorder = 0

def footer(slide, text='Mob2Con  |  RG 2.0  |  Reuniao Operacional 26/05/2026'):
    add_rect(slide, Inches(0), Inches(7.15), SW, Inches(0.35), fill=C_DARK)
    add_text(slide, text,
             Inches(0.3), Inches(7.17), Inches(12.73), Inches(0.3),
             font_size=Pt(9), font_color=rgb('#AABBDD'), align=PP_ALIGN.CENTER)

def section_divider(slide, label, color=None):
    c = color or C_ORANGE
    add_rect(slide, Inches(0), Inches(1.15), Inches(0.12), Inches(5.85), fill=c)

def add_image_slide(slide, img_path, left=Inches(0.3), top=Inches(1.25),
                    width=Inches(12.7), height=Inches(5.8)):
    if os.path.exists(img_path):
        slide.shapes.add_picture(img_path, left, top, width, height)
    else:
        add_text(slide, f'[IMAGEM NAO ENCONTRADA: {os.path.basename(img_path)}]',
                 left, top + height/2 - Inches(0.3), width, Inches(0.6),
                 font_size=Pt(12), font_color=C_RED, align=PP_ALIGN.CENTER)

def bullet_block(slide, items, left, top, width, height,
                 font_size=Pt(13), color=None, bullet='•', indent=False):
    fc = color or C_DARK
    lines = []
    for item in items:
        if isinstance(item, tuple):
            txt_i, opts = item
        else:
            txt_i = item
            opts = {}
        prefix = '    ' if indent else ''
        lines.append((f'{bullet} {txt_i}', {'size': opts.get('size', font_size),
                                              'bold': opts.get('bold', False),
                                              'color': opts.get('color', fc),
                                              'italic': opts.get('italic', False)}))
    add_multiline(slide, lines, left, top, width, height,
                  font_size=font_size, align=PP_ALIGN.LEFT)

def table_slide(slide, headers, rows, left, top, width, height,
                hdr_color=None, row_colors=None):
    from pptx.util import Pt
    n_cols = len(headers)
    n_rows = len(rows) + 1
    tbl = slide.shapes.add_table(n_rows, n_cols, left, top, width, height).table

    col_w = width // n_cols
    for i in range(n_cols):
        tbl.columns[i].width = col_w

    hc = hdr_color or C_DARK
    for j, h in enumerate(headers):
        cell = tbl.cell(0, j)
        cell.text = h
        cell.fill.solid()
        cell.fill.fore_color.rgb = hc
        p = cell.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        run = p.runs[0] if p.runs else p.add_run()
        run.font.bold = True
        run.font.size = Pt(11)
        run.font.color.rgb = C_WHITE

    for i, row in enumerate(rows):
        rc = (row_colors[i] if row_colors and i < len(row_colors)
              else (rgb('#F0F4FA') if i % 2 == 0 else C_WHITE))
        for j, val in enumerate(row):
            cell = tbl.cell(i+1, j)
            cell.text = str(val)
            cell.fill.solid()
            cell.fill.fore_color.rgb = rc
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT
            run = p.runs[0] if p.runs else p.add_run()
            run.font.size = Pt(10)
            run.font.color.rgb = C_DARK

def colored_card(slide, left, top, w, h, title, body_lines, hdr_color, body_color):
    add_rect(slide, left, top, w, h, fill=body_color,
             line_color=hdr_color, line_width=Pt(1.5))
    add_rect(slide, left, top, w, Inches(0.5), fill=hdr_color)
    add_text(slide, title, left + Inches(0.1), top + Inches(0.05),
             w - Inches(0.2), Inches(0.4),
             font_size=Pt(12), font_color=C_WHITE, bold=True)
    y_off = Inches(0.55)
    for line_txt in body_lines:
        add_text(slide, line_txt, left + Inches(0.12), top + y_off,
                 w - Inches(0.24), Inches(0.35),
                 font_size=Pt(10), font_color=C_DARK)
        y_off += Inches(0.32)

# ── APRESENTACAO ──────────────────────────────────────────────────────────────
prs = Presentation()
prs.slide_width  = SW
prs.slide_height = SH

base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
img_dir  = os.path.join(base_dir, 'mari2')

IMG_FLUXO_COM = os.path.join(img_dir, 'fluxograma_processo_rg2.png')
IMG_ORGANOG   = os.path.join(img_dir, 'organograma_rg2.png')
IMG_FLUXO_OP  = os.path.join(img_dir, 'fluxo_operacional_rg2.png')

# ════════════════════════════════════════════════════════════════════════════════
# BLOCO A — ABERTURA (Slides 1–5)
# ════════════════════════════════════════════════════════════════════════════════

# [01] CAPA
s = new_slide(prs)
add_rect(s, Inches(0), Inches(0), SW, SH, fill=C_DARK)
add_rect(s, Inches(0), Inches(2.5), SW, Inches(0.08), fill=C_ORANGE)
add_text(s, 'RG 2.0', Inches(0.6), Inches(1.0), Inches(12), Inches(1.2),
         font_size=Pt(54), font_color=C_ORANGE, bold=True, align=PP_ALIGN.LEFT)
add_text(s, 'Mapeamento Completo de Processos',
         Inches(0.6), Inches(2.0), Inches(12), Inches(0.7),
         font_size=Pt(24), font_color=C_WHITE, bold=False, align=PP_ALIGN.LEFT)
add_text(s, 'Mob2Con  |  Reuniao Operacional  |  26/05/2026',
         Inches(0.6), Inches(2.65), Inches(12), Inches(0.45),
         font_size=Pt(16), font_color=rgb('#AABBDD'), align=PP_ALIGN.LEFT)
add_text(s, 'Participantes: Marcelo  ·  Mariliana  ·  Wayand',
         Inches(0.6), Inches(3.15), Inches(12), Inches(0.4),
         font_size=Pt(14), font_color=rgb('#7A9CC8'), align=PP_ALIGN.LEFT)

for lbl_t, lval in [('COMERCIAL', '#E87228'), ('OPERACIONAL', '#2E7D32'), ('IC', '#7B3FA0')]:
    pass  # decorativo — mantido simples

# Blocos decorativos
for i, (t, c) in enumerate([('COMERCIAL', '#E87228'), ('IC', '#7B3FA0'), ('OPERACIONAL', '#2E7D32')]):
    add_rect(s, Inches(0.6 + i*3.2), Inches(4.2), Inches(2.8), Inches(0.6), fill=rgb(c))
    add_text(s, t, Inches(0.7 + i*3.2), Inches(4.28), Inches(2.6), Inches(0.45),
             font_size=Pt(13), font_color=C_WHITE, bold=True, align=PP_ALIGN.CENTER)

add_text(s, 'Slide 1 / 40', Inches(11.5), Inches(7.1), Inches(1.7), Inches(0.35),
         font_size=Pt(9), font_color=rgb('#5577AA'), align=PP_ALIGN.RIGHT)


# [02] AGENDA
s = new_slide(prs)
slide_bg(s, rgb('#F8F9FB'))
header_bar(s, 'AGENDA', '10 blocos — do diagnostico a equacao do sucesso')
footer(s)

agenda = [
    ('A', 'Abertura e Diagnóstico', '5 slides', C_ORANGE),
    ('B', 'Estrutura Organizacional', '4 slides', C_ORANGE),
    ('C', 'Mapa Mental RG 2.0', '1 slide',  C_PURPLE),
    ('D', 'Processo Comercial — 4 fases + modelos', '9 slides', C_GREEN),
    ('E', 'Processo Operacional — Sistematica + Gestao + Reports', '14 slides', C_GREEN),
    ('F', 'Papeis e Responsabilidades', '2 slides', C_BLUE),
    ('G', 'Ferramentas por Area', '1 slide',  C_BLUE),
    ('H', 'Gargalos Criticos Identificados', '1 slide',  C_RED),
    ('I', 'Proximas Acoes', '1 slide',  C_RED),
    ('J', 'Metricas de Sucesso e Encerramento', '2 slides', C_DARK),
]
for i, (letra, titulo, qtd, cor) in enumerate(agenda):
    row_y = Inches(1.3 + i * 0.56)
    add_rect(s, Inches(0.35), row_y, Inches(0.45), Inches(0.48), fill=cor)
    add_text(s, letra, Inches(0.35), row_y, Inches(0.45), Inches(0.48),
             font_size=Pt(14), font_color=C_WHITE, bold=True, align=PP_ALIGN.CENTER)
    add_text(s, titulo, Inches(0.9), row_y + Inches(0.07), Inches(9.5), Inches(0.38),
             font_size=Pt(13), font_color=C_DARK, bold=False)
    add_text(s, qtd, Inches(10.5), row_y + Inches(0.07), Inches(2.5), Inches(0.38),
             font_size=Pt(12), font_color=C_GRAY, align=PP_ALIGN.RIGHT)


# [03] MANIFESTO: O DIAGNOSTICO
s = new_slide(prs)
slide_bg(s, rgb('#1B3A6B'))
header_bar(s, 'O DIAGNOSTICO', 'Por que o RG 2.0 existe', bg=rgb('#0F2547'))
footer(s)
add_rect(s, Inches(0.3), Inches(1.3), Inches(12.73), Inches(2.5), fill=rgb('#0F2547'))
add_text(s, '"Nao evoluimos em processos, nem em ferramentas e muito menos',
         Inches(0.5), Inches(1.4), Inches(12.3), Inches(0.55),
         font_size=Pt(17), font_color=C_ORANGE, bold=True)
add_text(s, 'em pessoas para fazer as atividades de forma eficiente."',
         Inches(0.5), Inches(1.9), Inches(12.3), Inches(0.55),
         font_size=Pt(17), font_color=C_ORANGE, bold=True)
add_text(s, '"O processo nao e pessoa — escrevemos o processo primeiro,',
         Inches(0.5), Inches(2.55), Inches(12.3), Inches(0.45),
         font_size=Pt(15), font_color=C_WHITE)
add_text(s, 'depois buscamos quem se encaixa."',
         Inches(0.5), Inches(2.95), Inches(12.3), Inches(0.45),
         font_size=Pt(15), font_color=C_WHITE)

add_rect(s, Inches(0.3), Inches(3.9), Inches(12.73), Inches(1.3), fill=rgb('#C62828'))
add_text(s, 'GATILHO CONCRETO', Inches(0.5), Inches(3.95), Inches(12.3), Inches(0.4),
         font_size=Pt(12), font_color=C_WHITE, bold=True)
add_text(s, 'Cliente de ~R$ 30.000/mes sem atendimento adequado por falta de estrutura',
         Inches(0.5), Inches(4.35), Inches(12.3), Inches(0.45),
         font_size=Pt(14), font_color=C_WHITE, bold=True)
add_text(s, 'para gerir Grandes Contas. Urgencia revelou a ausencia de processos.',
         Inches(0.5), Inches(4.75), Inches(12.3), Inches(0.4),
         font_size=Pt(13), font_color=rgb('#FFCCCC'))


# [04] CONTEXTO: O QUE LEVOU AO RG 2.0
s = new_slide(prs)
slide_bg(s)
header_bar(s, 'CONTEXTO — O QUE LEVOU AO RG 2.0')
footer(s)
section_divider(s, '', C_ORANGE)

add_text(s, 'Diagnostico de partida:', Inches(0.5), Inches(1.3), Inches(12), Inches(0.45),
         font_size=Pt(15), font_color=C_DARK, bold=True)
bullet_block(s, [
    'Sem evolucao em processos',
    'Sem evolucao em ferramentas',
    'Sem evolucao em pessoas para execucao eficiente',
    'Situacao catalisadora: grande conta descoberta = urgencia imediata',
], Inches(0.5), Inches(1.75), Inches(6.0), Inches(2.0),
font_size=Pt(13), color=C_DARK)

add_text(s, 'Objetivo desta sessao:', Inches(6.8), Inches(1.3), Inches(6.0), Inches(0.45),
         font_size=Pt(15), font_color=C_DARK, bold=True)
for i, t in enumerate(['1. Documentar processos ANTES de definir pessoas',
                        '2. Identificar gaps estruturais',
                        '3. Definir perfil de quem se encaixa',
                        '4. Escopo: comercial + operacional + ferramentas + rituais']):
    add_text(s, t, Inches(6.8), Inches(1.75 + i * 0.52), Inches(6.2), Inches(0.48),
             font_size=Pt(13), font_color=C_DARK)

add_rect(s, Inches(0.3), Inches(4.05), Inches(12.73), Inches(1.1), fill=C_BL_L)
add_text(s, 'PRINCIPIO FUNDANTE:', Inches(0.5), Inches(4.1), Inches(12.3), Inches(0.38),
         font_size=Pt(12), font_color=C_BLUE, bold=True)
add_text(s, '"Toda vez que se modela para pessoas, o processo quebra quando a pessoa sai."',
         Inches(0.5), Inches(4.45), Inches(12.3), Inches(0.55),
         font_size=Pt(14), font_color=C_DARK, bold=True)


# [05] PRINCIPIO: PROCESSO != PESSOA
s = new_slide(prs)
slide_bg(s)
header_bar(s, 'PRINCIPIO FUNDANTE — PROCESSO  =/=  PESSOA')
footer(s)
section_divider(s, '', C_ORANGE)

add_rect(s, Inches(0.3), Inches(1.3), Inches(12.73), Inches(1.5), fill=C_DARK)
add_text(s, '"Toda vez que se modela para pessoas, o processo',
         Inches(0.5), Inches(1.38), Inches(12.3), Inches(0.55),
         font_size=Pt(18), font_color=C_WHITE, bold=True)
add_text(s, 'quebra quando a pessoa sai."',
         Inches(0.5), Inches(1.88), Inches(12.3), Inches(0.55),
         font_size=Pt(18), font_color=C_ORANGE, bold=True)

add_text(s, 'Metodologia adotada:', Inches(0.4), Inches(3.0), Inches(12), Inches(0.4),
         font_size=Pt(15), font_color=C_DARK, bold=True)

steps = [
    ('1', 'Mapear o processo ideal', C_ORANGE),
    ('2', 'Identificar os gaps', C_BLUE),
    ('3', 'Definir o perfil de quem se encaixa', C_GREEN),
    ('4', 'Contratar / alocar', C_PURPLE),
]
for i, (num, desc, cor) in enumerate(steps):
    bx = Inches(0.4 + i * 3.2)
    add_rect(s, bx, Inches(3.5), Inches(3.0), Inches(1.6), fill=cor)
    add_text(s, num, bx, Inches(3.52), Inches(3.0), Inches(0.55),
             font_size=Pt(28), font_color=C_WHITE, bold=True, align=PP_ALIGN.CENTER)
    add_text(s, desc, bx + Inches(0.1), Inches(4.1), Inches(2.8), Inches(0.9),
             font_size=Pt(12), font_color=C_WHITE, align=PP_ALIGN.CENTER)

add_rect(s, Inches(0.3), Inches(5.3), Inches(12.73), Inches(0.65), fill=C_OR_L)
add_text(s, 'Escopo desta sessao: comercial + operacional + ferramentas + rituais',
         Inches(0.5), Inches(5.38), Inches(12.3), Inches(0.5),
         font_size=Pt(14), font_color=C_ORANGE, bold=True)


# ════════════════════════════════════════════════════════════════════════════════
# BLOCO B — ESTRUTURA ORGANIZACIONAL (Slides 6–9)
# ════════════════════════════════════════════════════════════════════════════════

# [06] ORGANOGRAMA COMPLETO
s = new_slide(prs)
slide_bg(s)
header_bar(s, 'ORGANOGRAMA RG 2.0', 'Estrutura de papeis, responsabilidades e gaps')
footer(s)
add_image_slide(s, IMG_ORGANOG, top=Inches(1.22), height=Inches(5.75))


# [07] COMERCIAL: 3 PERFIS
s = new_slide(prs)
slide_bg(s)
header_bar(s, 'COMERCIAL — 3 PERFIS E SEUS PAPEIS', bg=C_ORANGE)
footer(s)
section_divider(s, '', C_ORANGE)

cards = [
    ('GESTOR DE GRANDES CONTAS (Nacional)',
     ['Dono do numero — 80% faturamento (Pareto)',
      'Coordena com K-Account (NUNCA bypassa)',
      'Quanto mais relacionamento = melhores resultados',
      'Ferramentas: HubSpot [OK]  |  Rituais [A CRIAR]',
      'Rituais: semanal (relacionamento) + mensal (fechamento)'],
     C_ORANGE, C_OR_L),
    ('KEY ACCOUNT DEDICADO (Regional)',
     ['Grandes carteiras de fornecedor (ex: WBS, BRF)',
      'Ponto de contato permanente da rede',
      'Acesso ao HubSpot [OK]',
      'Recebe leads da IC e fecha com a rede'],
     C_GREEN, C_GR_L),
    ('KEY ACCOUNT COMPARTILHADO (Regional)',
     ['Carteiras menores — multiplas redes',
      'Acesso ao HubSpot [OK]',
      'Sem reuniao recorrente: dash automatico + book mensal'],
     C_BLUE, C_BL_L),
]
for i, (title, items, cor, bcor) in enumerate(cards):
    bx = Inches(0.35 + i * 4.35)
    colored_card(s, bx, Inches(1.3), Inches(4.1), Inches(5.7),
                 title, items, cor, bcor)


# [08] IC — PAPEL E GAP
s = new_slide(prs)
slide_bg(s)
header_bar(s, 'INTELIGENCIA COMERCIAL (IC) — PAPEL E GAP', bg=C_PURPLE)
footer(s)
section_divider(s, '', C_PURPLE)

add_text(s, 'Coordenador IBI — Mariliana', Inches(0.4), Inches(1.3), Inches(12), Inches(0.5),
         font_size=Pt(18), font_color=C_PURPLE, bold=True)

bullet_block(s, [
    ('[OK]  Gera e popula Lista Target no HubSpot',
     {'bold': True, 'color': C_GREEN}),
    ('[OK]  Controla BI Comercial da MOB',
     {'bold': True, 'color': C_GREEN}),
    ('[VAGO]  Aloca leads entre funil Nacional e Regional — NINGUEM EXECUTA ESTA FUNCAO',
     {'bold': True, 'color': C_RED}),
    ('[A CRIAR]  Define KPIs e rituais de negociacao',
     {'bold': True, 'color': C_RED}),
], Inches(0.4), Inches(1.85), Inches(8.0), Inches(2.2),
font_size=Pt(13), color=C_DARK)

add_rect(s, Inches(8.5), Inches(1.3), Inches(4.5), Inches(3.5), fill=C_RD_L)
add_text(s, 'IMPACTO DO GAP', Inches(8.6), Inches(1.35), Inches(4.3), Inches(0.45),
         font_size=Pt(13), font_color=C_RED, bold=True)
add_text(s, 'Lista gerada — mas ninguem direciona os leads para a rota certa (Nacional vs. Regional).',
         Inches(8.6), Inches(1.8), Inches(4.3), Inches(1.5),
         font_size=Pt(13), font_color=C_DARK)
add_text(s, 'Funil populado mas sem alocacao = leads perdidos.',
         Inches(8.6), Inches(3.1), Inches(4.3), Inches(0.6),
         font_size=Pt(13), font_color=C_RED, bold=True)

add_rect(s, Inches(0.3), Inches(4.2), Inches(12.73), Inches(0.9), fill=C_DARK)
add_text(s, 'Proxima acao: Mariliana define o criterio de alocacao Nacional x Regional [URGENTE]',
         Inches(0.5), Inches(4.3), Inches(12.3), Inches(0.65),
         font_size=Pt(14), font_color=C_ORANGE, bold=True)


# [09] OPERACIONAL: 3 PILARES
s = new_slide(prs)
slide_bg(s)
header_bar(s, 'OPERACIONAL — TRES PILARES', bg=C_GREEN)
footer(s)
section_divider(s, '', C_GREEN)

pilares = [
    ('GESTAO DE PROMOTORES',
     ['Monitora horas entregues vs. vendidas',
      'Treina utilizacao MobConnect',
      'Solicita ajustes pontuais na sistematica',
      'Acompanha abatimentos de agencias'],
     C_GREEN, C_GR_L),
    ('SISTEMATICA',
     ['Responsavel pelo setup inicial',
      'Executa ajustes especiais (fora da rotina)',
      'Formula: Verba ÷ R$45 = Horas disponiveis',
      '[GAP]  Calculo ainda em planilha separada'],
     C_GREEN, C_GR_L),
    ('REPORTS',
     ['Central de Analise Radar/Piloto [A CONTRATAR]',
      'Prestacao de Contas: rede e fornecedores',
      'Financeiro: 4 apuracoes mensais',
      'Pre-req: dashboard de indicadores pronto'],
     C_GREEN, C_GR_L),
]
for i, (title, items, cor, bcor) in enumerate(pilares):
    bx = Inches(0.35 + i * 4.35)
    colored_card(s, bx, Inches(1.3), Inches(4.1), Inches(5.8),
                 title, items, cor, bcor)


# ════════════════════════════════════════════════════════════════════════════════
# BLOCO C — MAPA MENTAL (Slide 10)
# ════════════════════════════════════════════════════════════════════════════════

# [10] MAPA MENTAL — VISAO 360
s = new_slide(prs)
slide_bg(s)
header_bar(s, 'MAPA MENTAL — VISAO 360° RG 2.0', 'Tres grandes ramos: Comercial · Operacional · Gargalos')
footer(s)
section_divider(s, '', C_DARK)

# Mapa mental textual (sem imagem gerada ainda — estrutura visual em colunas)
add_rect(s, Inches(5.8), Inches(2.7), Inches(1.8), Inches(0.7), fill=C_DARK)
add_text(s, 'RG 2.0', Inches(5.8), Inches(2.78), Inches(1.8), Inches(0.55),
         font_size=Pt(16), font_color=C_WHITE, bold=True, align=PP_ALIGN.CENTER)

ramos = [
    (Inches(0.2), Inches(1.3), Inches(4.0), Inches(5.8), 'PROCESSO COMERCIAL', C_ORANGE,
     ['Nacional / Grandes Contas',
      '  + Ferramentas + Rituais [A CRIAR]',
      '  + Pareto 80/20',
      'Regional K-Account',
      '  + Dedicado: grandes carteiras',
      '  + Compartilhado: multiplas redes',
      '3 Modelos de Negociacao',
      '  Modelo A: Account Dedicado',
      '  Modelo B: Compartilhado',
      '  Modelo C: Rede Negociadora (Big Box)']),
    (Inches(4.65), Inches(1.3), Inches(4.0), Inches(5.8), 'PROCESSO OPERACIONAL', C_GREEN,
     ['Sistematica',
      '  + Formula: Verba ÷ 45 = Horas',
      '  + [GAP] calculo manual',
      'Gestao Promotores',
      '  + 3 cenarios de horas',
      '  + Absenteismo + Abatimentos',
      'Reports',
      '  + Radar/Piloto [A CONTRATAR]',
      '  + Prestacao rede + fornecedor',
      '  + Financeiro: 4 apuracoes']),
    (Inches(9.1), Inches(1.3), Inches(4.0), Inches(5.8), 'GARGALOS CRITICOS', C_RED,
     ['[1] Sistematica nao automatizada',
      '[2] Dashboard inexistente',
      '[3] Rituais da rede fora HubSpot',
      '[4] Coord. IBI sem papel definido',
      '[5] BI RG sem feed para dashboards',
      '[6] Ritual retorno negociador Big Box',
      '[7] Processos nao documentados',
      '[8] Sistematica operacional profunda'
      '    nova sessao necessaria']),
]
for (bx, by, bw, bh, title, cor, items) in ramos:
    add_rect(s, bx, by, bw, Inches(0.55), fill=cor)
    add_text(s, title, bx + Inches(0.1), by + Inches(0.05), bw - Inches(0.2), Inches(0.45),
             font_size=Pt(11), font_color=C_WHITE, bold=True, align=PP_ALIGN.CENTER)
    add_rect(s, bx, by + Inches(0.55), bw, bh - Inches(0.55),
             fill=rgb('#FAFAFA'), line_color=cor, line_width=Pt(1.5))
    for j, it in enumerate(items):
        add_text(s, it, bx + Inches(0.12), by + Inches(0.65 + j * 0.46),
                 bw - Inches(0.24), Inches(0.44),
                 font_size=Pt(9.5), font_color=C_DARK)


# ════════════════════════════════════════════════════════════════════════════════
# BLOCO D — PROCESSO COMERCIAL (Slides 11–19)
# ════════════════════════════════════════════════════════════════════════════════

# [11] VISAO GERAL — 4 FASES (imagem swim lane)
s = new_slide(prs)
slide_bg(s)
header_bar(s, 'PROCESSO COMERCIAL — VISAO GERAL (4 FASES)', bg=C_ORANGE)
footer(s)
add_image_slide(s, IMG_FLUXO_COM)


# [12] FASE 1 — PREPARACAO
s = new_slide(prs)
slide_bg(s)
header_bar(s, 'FASE 1 — PREPARACAO E ORGANIZACAO', bg=C_ORANGE)
footer(s)
section_divider(s, '', C_ORANGE)

for cx, ttl, cor, bcor, items in [
    (Inches(0.4), 'COMERCIAL RG', C_ORANGE, C_OR_L,
     ['Head define meta para novos fornecedores',
      'Define o alvo quantitativo do periodo',
      'Referencia para IC gerar a Lista Target']),
    (Inches(6.9), 'IC — INTELIGENCIA COMERCIAL', C_PURPLE, C_PU_L,
     ['Atualiza Lista Target separada por Nacional e Regional',
      'Carga automatica para Funil HubSpot (integracao automatizada)',
      'RESULTADO: Funil populado e segmentado por rota']),
]:
    colored_card(s, cx, Inches(1.3), Inches(6.0), Inches(4.0),
                 ttl, items, cor, bcor)

add_rect(s, Inches(0.3), Inches(5.5), Inches(12.73), Inches(0.75), fill=C_GR_L)
add_text(s, 'OUTPUT DA FASE 1:  Funil HubSpot populado e segmentado (Nacional + Regional)',
         Inches(0.5), Inches(5.58), Inches(12.3), Inches(0.55),
         font_size=Pt(14), font_color=C_GREEN, bold=True)


# [13] FASE 2 — KA NACIONAL
s = new_slide(prs)
slide_bg(s)
header_bar(s, 'FASE 2 — PROSPECCAO: KEY ACCOUNT NACIONAL', bg=C_GREEN)
footer(s)
section_divider(s, '', C_GREEN)

steps13 = [
    ('1', 'Acessa Lista e trabalha nas oportunidades', ''),
    ('2', 'Faz contato com fornecedor e apresenta o projeto', 'METRICAS HubSpot nesta etapa:'),
    ('3', 'Registro de negocio no HubSpot', ''),
]
for i, (num, desc, sub) in enumerate(steps13):
    bx = Inches(0.4 + i * 4.3)
    add_rect(s, bx, Inches(1.3), Inches(4.0), Inches(2.0), fill=C_GREEN, line_color=C_GREEN)
    add_text(s, num, bx, Inches(1.32), Inches(4.0), Inches(0.65),
             font_size=Pt(28), font_color=C_WHITE, bold=True, align=PP_ALIGN.CENTER)
    add_rect(s, bx, Inches(1.95), Inches(4.0), Inches(1.35), fill=C_GR_L)
    add_text(s, desc, bx + Inches(0.1), Inches(2.0), Inches(3.8), Inches(1.2),
             font_size=Pt(12), font_color=C_DARK)
    if sub:
        add_text(s, sub, bx + Inches(0.1), Inches(3.15), Inches(3.8), Inches(0.4),
                 font_size=Pt(10), font_color=C_GREEN, bold=True)

add_rect(s, Inches(0.3), Inches(3.5), Inches(12.73), Inches(2.2), fill=C_BL_L)
add_text(s, 'METRICAS REGISTRADAS NO HUBSPOT (na etapa de contato):', Inches(0.5), Inches(3.55),
         Inches(12.3), Inches(0.45), font_size=Pt(13), font_color=C_BLUE, bold=True)
bullet_block(s, ['% Leads trabalhados', '% Sem movimentacao',
                  '% Sucesso / Total', '% Sucesso / Trabalhados'],
             Inches(0.5), Inches(4.0), Inches(12.3), Inches(1.5),
             font_size=Pt(13), color=C_DARK)


# [14] FASE 2 — KA REGIONAL + REDE
s = new_slide(prs)
slide_bg(s)
header_bar(s, 'FASE 2 — PROSPECCAO: KEY ACCOUNT REGIONAL + REDE', bg=C_GREEN)
footer(s)
section_divider(s, '', C_GREEN)

add_text(s, 'KEY ACCOUNT REGIONAL', Inches(0.4), Inches(1.3), Inches(8.5), Inches(0.4),
         font_size=Pt(14), font_color=C_GREEN, bold=True)
bullet_block(s, [
    'Dedicado ou Compartilhado: acessa lista e trabalha oportunidades',
    'Faz contato com fornecedor, valida aderencia e interesse',
    'Mapeia outras oportunidades com a REDE',
    '[DECISAO] Tem negociador da rede?',
    '   SIM: Envia para negociador (disparo e-mail automatico HubSpot) → Registro HubSpot',
    '   NAO: Segue fluxo direto (como nacional)',
], Inches(0.4), Inches(1.72), Inches(8.3), Inches(2.5),
font_size=Pt(12), color=C_DARK)

add_rect(s, Inches(9.0), Inches(1.3), Inches(4.1), Inches(2.7), fill=C_RD_L)
add_text(s, 'REDE (sem acesso ao HubSpot)', Inches(9.1), Inches(1.35), Inches(3.9), Inches(0.4),
         font_size=Pt(12), font_color=C_RED, bold=True)
for t in ['Negociador: recorrencia semanal para retorno dos resultados',
           'Processo MANUAL — fora do HubSpot',
           '[GAP CRITICO] Ritual de retorno nao rastreado']:
    add_text(s, t, Inches(9.1), Inches(1.8), Inches(3.9), Inches(0.55),
             font_size=Pt(11), font_color=C_DARK)

add_rect(s, Inches(0.3), Inches(4.3), Inches(12.73), Inches(0.8), fill=C_DARK)
add_text(s, '[GATEWAY FORNECEDOR]  Qualificado? NAO → Descartado no HubSpot',
         Inches(0.5), Inches(4.42), Inches(12.3), Inches(0.55),
         font_size=Pt(14), font_color=C_ORANGE, bold=True)


# [15] FASE 3 — FECHAMENTO
s = new_slide(prs)
slide_bg(s)
header_bar(s, 'FASE 3 — FECHAMENTO', bg=C_GREEN2)
footer(s)
section_divider(s, '', C_GREEN2)

for bx, ttl, cor, bcor, items in [
    (Inches(0.35), 'COMERCIAL RG', C_ORANGE, C_OR_L,
     ['[DECISAO] Ja tem Mob Control?',
      '   SIM → Conecta time de Dados com TI da Rede (vai p/ Fase 4)',
      '   NAO → Segue para aditivo de contrato']),
    (Inches(6.85), 'OUTRAS AREAS MOB', C_PURPLE, C_PU_L,
     ['Aditivo de contrato para adicao de produto',
      '[DECISAO] Tem integracao de dados?',
      '   SIM → Segue para Implantacao',
      '   NAO → Rede recebe modelo de integracao (Fase 4)']),
]:
    colored_card(s, bx, Inches(1.3), Inches(6.0), Inches(4.5),
                 ttl, items, cor, bcor)

add_rect(s, Inches(0.3), Inches(6.0), Inches(12.73), Inches(0.75), fill=C_BL_L)
add_text(s, 'OUTPUT FASE 3:  Decisao sobre modelo de integracao + aditivo formalizado',
         Inches(0.5), Inches(6.1), Inches(12.3), Inches(0.55),
         font_size=Pt(13), font_color=C_BLUE, bold=True)


# [16] FASE 4 — INTEGRACAO E SETUP
s = new_slide(prs)
slide_bg(s)
header_bar(s, 'FASE 4 — INTEGRACAO E SETUP', bg=C_PURPLE)
footer(s)
section_divider(s, '', C_PURPLE)

for bx, ttl, cor, bcor, items in [
    (Inches(0.35), 'COMERCIAL RG', C_ORANGE, C_OR_L,
     ['Conecta time de Dados com TI da Rede',
      'Garante que a integracao tecnica e iniciada',
      'Responsavel pelo handoff para o operacional']),
    (Inches(6.85), 'REDE', C_GREEN, C_GR_L,
     ['Recebe modelo de integracao',
      'Aceita modelo proposto OU apresenta alternativa',
      'RESULTADO: Rede integrada ao MobControl']),
]:
    colored_card(s, bx, Inches(1.3), Inches(6.0), Inches(4.0),
                 ttl, items, cor, bcor)

add_rect(s, Inches(0.3), Inches(5.5), Inches(12.73), Inches(0.9), fill=C_DARK)
add_text(s, 'OUTPUT FINAL DO PROCESSO COMERCIAL:  Rede integrada ao MobControl — processo operacional inicia',
         Inches(0.5), Inches(5.62), Inches(12.3), Inches(0.65),
         font_size=Pt(14), font_color=C_WHITE, bold=True)


# [17] NACIONAL x REGIONAL: PARETO 80/20
s = new_slide(prs)
slide_bg(s)
header_bar(s, 'NACIONAL x REGIONAL — PARETO 80/20', bg=C_ORANGE)
footer(s)
section_divider(s, '', C_ORANGE)

for bx, ttl, cor, bcor, items in [
    (Inches(0.35), 'NACIONAL — Grandes Contas', C_ORANGE, C_OR_L,
     ['Criterio: 80% faturamento, 20% em quantidade',
      'Um unico Gestor de Grandes Contas',
      'Mais relacionamento = melhores resultados',
      'Ferramentas: Lista Target [OK]  |  Funil HubSpot [OK]',
      'Rituais: [A CRIAR] semanal (relacionamento) + mensal (fechamento)']),
    (Inches(6.85), 'REGIONAL — Contas Menores', C_BLUE, C_BL_L,
     ['Criterio: 20% faturamento, 80% em quantidade',
      'K-Account Dedicado: grandes carteiras (ex: WBS, BRF)',
      'K-Account Compartilhado: carteiras menores, multiplas redes',
      'Sem reuniao recorrente: dash automatico + book mensal']),
]:
    colored_card(s, bx, Inches(1.3), Inches(6.0), Inches(5.4),
                 ttl, items, cor, bcor)


# [18] 3 MODELOS DE NEGOCIACAO COM A REDE
s = new_slide(prs)
slide_bg(s)
header_bar(s, '3 MODELOS DE NEGOCIACAO COM A REDE', bg=C_DARK)
footer(s)

headers18 = ['MODELO', 'SITUACAO', 'QUEM NEGOCIA', 'HUBSPOT', 'OBSERVACAO']
rows18 = [
    ['A — Account Dedicado',
     'Grandes carteiras (ex: JBS, BRF)',
     'Gestor Nacional (dono do numero)',
     '[OK] SIM',
     'Mais relacionamento = melhor resultado'],
    ['B — Account Compartilhado',
     'Carteiras menores, multiplas redes',
     'K-Account Regional',
     '[OK] SIM',
     'Sem reuniao recorrente: dash + book auto'],
    ['C — Rede Negociadora (Big Box)',
     'Rede assume negociacao c/ fornecedores',
     'Negociador da propria rede',
     '[CRITICO] NAO — custo ~USD 100-200/licenca',
     '[GAP] Ritual de retorno NAO EXISTE'],
]
rc18 = [C_OR_L, rgb('#E8F5E9'), C_RD_L]
table_slide(s, headers18, rows18, Inches(0.3), Inches(1.3), Inches(12.73), Inches(3.5),
            hdr_color=C_DARK, row_colors=rc18)

add_rect(s, Inches(0.3), Inches(5.0), Inches(12.73), Inches(1.1), fill=C_RD_L)
add_text(s, '[GARGALO MODELO C]', Inches(0.5), Inches(5.05), Inches(12.3), Inches(0.4),
         font_size=Pt(13), font_color=C_RED, bold=True)
add_text(s, 'Negociador da rede nao tem acesso ao HubSpot (custo inviavel). Recebe Big Box (pacote pre-definido). Ritual de retorno dos resultados NAO EXISTE — informacao fica na cabeca do negociador, sem rastreabilidade.',
         Inches(0.5), Inches(5.45), Inches(12.3), Inches(0.6),
         font_size=Pt(12), font_color=C_DARK)


# [19] REGRA DE COORDENACAO: NACIONAL x K-ACCOUNT
s = new_slide(prs)
slide_bg(s)
header_bar(s, 'REGRA DE COORDENACAO — NACIONAL x K-ACCOUNT', bg=C_DARK)
footer(s)
section_divider(s, '', C_ORANGE)

add_rect(s, Inches(0.3), Inches(1.3), Inches(12.73), Inches(0.65), fill=C_ORANGE)
add_text(s, 'Gestor Nacional NUNCA bypassa o K-Account da conta.',
         Inches(0.5), Inches(1.38), Inches(12.3), Inches(0.5),
         font_size=Pt(16), font_color=C_WHITE, bold=True)

add_text(s, 'Logica:', Inches(0.4), Inches(2.1), Inches(12), Inches(0.4),
         font_size=Pt(14), font_color=C_DARK, bold=True)
bullet_block(s, [
    'K-Account = ponto de contato permanente da conta',
    'Gestor Nacional = dono do numero = lidera a tratativa',
    'Quando fornecedor nacional aparece em conta regional:',
    '   → Gestor Nacional aciona o K-Account',
    '   → K-Account faz o contato e fecha com a rede',
    '   → Gestor Nacional indica, K-Account negocia local',
], Inches(0.4), Inches(2.55), Inches(7.5), Inches(3.0),
font_size=Pt(13), color=C_DARK)

add_rect(s, Inches(8.0), Inches(2.1), Inches(5.0), Inches(3.5), fill=C_BL_L)
add_text(s, 'EXEMPLO REAL DISCUTIDO:', Inches(8.1), Inches(2.15), Inches(4.8), Inches(0.4),
         font_size=Pt(12), font_color=C_BLUE, bold=True)
add_text(s, '"Colgate quer comprar uma hora no Big Box. Gestor Nacional NAO fala direto com o Big Box. Aciona o K-Account que cuida dessa rede, e juntos conduzem a negociacao."',
         Inches(8.1), Inches(2.6), Inches(4.8), Inches(2.0),
         font_size=Pt(13), font_color=C_DARK)
add_text(s, 'Motivo: relacionamento e do K-Account; responsabilidade do numero e do Gestor Nacional.',
         Inches(8.1), Inches(4.7), Inches(4.8), Inches(0.7),
         font_size=Pt(12), font_color=C_GREEN, bold=True)


# ════════════════════════════════════════════════════════════════════════════════
# BLOCO E — PROCESSO OPERACIONAL (Slides 20–33)
# ════════════════════════════════════════════════════════════════════════════════

# [20] VISAO GERAL OPERACIONAL
s = new_slide(prs)
slide_bg(s)
header_bar(s, 'PROCESSO OPERACIONAL — VISAO GERAL', bg=C_GREEN)
footer(s)
add_image_slide(s, IMG_FLUXO_OP, top=Inches(1.22), height=Inches(5.75))


# [21] SISTEMATICA: CONCEITO E FORMULA
s = new_slide(prs)
slide_bg(s)
header_bar(s, 'SISTEMATICA — CONCEITO E FORMULA CENTRAL', bg=C_GREEN)
footer(s)
section_divider(s, '', C_GREEN)

add_text(s, 'Definicao:', Inches(0.4), Inches(1.3), Inches(12), Inches(0.4),
         font_size=Pt(14), font_color=C_DARK, bold=True)
add_text(s, 'Mecanismo que transforma o valor vendido nas negociacoes em horas de atendimento para promotores.',
         Inches(0.4), Inches(1.72), Inches(12), Inches(0.6),
         font_size=Pt(14), font_color=C_DARK)

add_rect(s, Inches(1.5), Inches(2.5), Inches(10.0), Inches(1.2), fill=C_DARK)
add_text(s, 'FORMULA CENTRAL:', Inches(1.7), Inches(2.55), Inches(9.6), Inches(0.4),
         font_size=Pt(12), font_color=C_ORANGE, bold=True, align=PP_ALIGN.CENTER)
add_text(s, 'Valor Vendido  ÷  R$ 45  =  Horas Disponíveis',
         Inches(1.7), Inches(2.95), Inches(9.6), Inches(0.65),
         font_size=Pt(22), font_color=C_WHITE, bold=True, align=PP_ALIGN.CENTER)

add_rect(s, Inches(3.5), Inches(3.85), Inches(6.0), Inches(0.65), fill=C_GR_L)
add_text(s, 'Exemplo: R$ 9.000  ÷  R$ 45  =  200 horas disponíveis',
         Inches(3.6), Inches(3.9), Inches(5.8), Inches(0.55),
         font_size=Pt(14), font_color=C_GREEN, bold=True, align=PP_ALIGN.CENTER)

add_text(s, 'Dois papeis distintos no processo:',
         Inches(0.4), Inches(4.65), Inches(12), Inches(0.4),
         font_size=Pt(13), font_color=C_DARK, bold=True)
bullet_block(s, [
    'Suporte: treina a ferramenta (MobConnect)',
    'Operacional: treina as melhores praticas do processo',
], Inches(0.4), Inches(5.1), Inches(12), Inches(1.0), font_size=Pt(13), color=C_DARK)


# [22] SISTEMATICA: ENTRADAS E SAIDA
s = new_slide(prs)
slide_bg(s)
header_bar(s, 'SISTEMATICA — ENTRADAS E SAIDA', bg=C_GREEN)
footer(s)
section_divider(s, '', C_GREEN)

headers22 = ['ENTRADA', 'DESCRICAO', 'ORIGEM']
rows22 = [
    ['Fornecedor', 'Quem comprou — quem sera atendido', 'HubSpot (fechamento)'],
    ['Verba', 'Quanto pagou — custo do atendimento', 'HubSpot (negociacao)'],
    ['Produto / Escopo', 'O que comprou — quais lojas', 'HubSpot (contrato)'],
    ['Servicos extras', 'Adicionais solicitados', 'HubSpot (negociacao)'],
]
table_slide(s, headers22, rows22,
            Inches(0.3), Inches(1.3), Inches(12.73), Inches(2.5),
            hdr_color=C_GREEN)

add_rect(s, Inches(0.3), Inches(4.0), Inches(12.73), Inches(0.75), fill=C_GR_L)
add_text(s, 'SAIDA:  Atividades parametrizadas no MobConnect (Quem atende + quais lojas + quais fornecedores)',
         Inches(0.5), Inches(4.1), Inches(12.3), Inches(0.55),
         font_size=Pt(13), font_color=C_GREEN, bold=True)

add_rect(s, Inches(0.3), Inches(4.9), Inches(12.73), Inches(1.4), fill=C_RD_L)
add_text(s, '[GAP CRITICO]', Inches(0.5), Inches(4.95), Inches(12.3), Inches(0.4),
         font_size=Pt(14), font_color=C_RED, bold=True)
add_text(s, 'Dados EXISTEM no HubSpot, mas calculo e feito em PLANILHA SEPARADA — nao automatizado. Requer intervencao diaria: absenteismo, troca de fornecedor, saida de cobertura.',
         Inches(0.5), Inches(5.35), Inches(12.3), Inches(0.85),
         font_size=Pt(13), font_color=C_DARK)


# [23] GESTAO DE PROMOTORES: METRICA CENTRAL
s = new_slide(prs)
slide_bg(s)
header_bar(s, 'GESTAO DE PROMOTORES — METRICA CENTRAL', bg=C_GREEN)
footer(s)
section_divider(s, '', C_GREEN)

add_rect(s, Inches(1.5), Inches(1.4), Inches(10.0), Inches(1.3), fill=C_DARK)
add_text(s, 'EQUACAO BASE:', Inches(1.7), Inches(1.45), Inches(9.6), Inches(0.4),
         font_size=Pt(12), font_color=C_ORANGE, bold=True, align=PP_ALIGN.CENTER)
add_text(s, 'Horas ENTREGUES  vs.  Horas VENDIDAS',
         Inches(1.7), Inches(1.85), Inches(9.6), Inches(0.65),
         font_size=Pt(22), font_color=C_WHITE, bold=True, align=PP_ALIGN.CENTER)

add_text(s, 'Esta metrica governa TODAS as decisoes operacionais.',
         Inches(0.4), Inches(2.85), Inches(12), Inches(0.5),
         font_size=Pt(14), font_color=C_DARK, bold=True)

add_rect(s, Inches(0.3), Inches(3.45), Inches(12.73), Inches(2.5), fill=C_GR_L)
add_text(s, 'Report semanal para Head RG:', Inches(0.5), Inches(3.5), Inches(12.3), Inches(0.45),
         font_size=Pt(14), font_color=C_GREEN, bold=True)
bullet_block(s, [
    'Quais redes estao abaixo do contratado',
    'O que foi feito',
    'Houve mudancas na sistematica?',
    'Foco: horas e absenteismo',
], Inches(0.5), Inches(3.95), Inches(12.3), Inches(1.8),
font_size=Pt(13), color=C_DARK)


# [24] GESTAO DE PROMOTORES: 3 CENARIOS
s = new_slide(prs)
slide_bg(s)
header_bar(s, 'GESTAO DE PROMOTORES — 3 CENARIOS', bg=C_GREEN)
footer(s)

cenarios = [
    ('CENARIO A\nEntregues > Vendidas',
     ['Causa: desconto excessivo na negociacao',
      '(lista target saiu com horas ideais,',
      ' negociacao foi ruim — problema COMERCIAL)',
      'Acao: verificar horas ideais da lista target',
      'Escalacao: Comercial deve renegociar'],
     C_ORANGE, C_OR_L),
    ('CENARIO B\nEntregues < Vendidas (Pontual)',
     ['Causa: absenteismo isolado do promotor',
      '[SEM ALERTA AUTOMATICO — GAP CRITICO]',
      'Acao: reposicao emergencial / hora extra',
      'Proximo passo: criar plano de acao com KPI'],
     C_RED, C_RD_L),
    ('CENARIO C\nEntregues < Vendidas (Recorrente)',
     ['Causa: problema estrutural de equipe',
      'Acao: revisao da equipe completa',
      'Escalacao: Head RG',
      'Requer analise estrutural do projeto'],
     C_BLUE, C_BL_L),
]
for i, (ttl, items, cor, bcor) in enumerate(cenarios):
    bx = Inches(0.35 + i * 4.35)
    colored_card(s, bx, Inches(1.25), Inches(4.1), Inches(6.0),
                 ttl, items, cor, bcor)


# [25] GESTAO PROMOTORES: KPIs A CONSTRUIR
s = new_slide(prs)
slide_bg(s)
header_bar(s, 'GESTAO DE PROMOTORES — KPIs A CONSTRUIR', bg=C_GREEN)
footer(s)
section_divider(s, '', C_GREEN)

headers25 = ['KPI', 'OBJETO', 'FREQUENCIA', 'RESPONSAVEL']
rows25 = [
    ['KPI da Sistematica', 'Horas vendidas vs. entregues por rede', 'Semanal', 'Operacional'],
    ['KPI do Promotor', 'Indice de absenteismo (pontual vs. recorrente)', 'Diario / Semanal', 'Operacional'],
    ['KPI de Abatimentos', 'Descontos nas NFs de agencia pendentes', 'Mensal', 'Financeiro'],
]
table_slide(s, headers25, rows25,
            Inches(0.3), Inches(1.3), Inches(12.73), Inches(2.5),
            hdr_color=C_GREEN)

add_rect(s, Inches(0.3), Inches(4.0), Inches(12.73), Inches(0.8), fill=C_RD_L)
add_text(s, '[STATUS ATUAL]  Nenhum destes KPIs existe hoje. Precisam ser criados antes da contratacao da Central de Analise.',
         Inches(0.5), Inches(4.08), Inches(12.3), Inches(0.65),
         font_size=Pt(13), font_color=C_RED, bold=True)


# [26] CENTRAL DE ANALISE: PERFIL RADAR/PILOTO
s = new_slide(prs)
slide_bg(s)
header_bar(s, 'CENTRAL DE ANALISE — PERFIL RADAR / PILOTO', bg=C_PURPLE)
footer(s)
section_divider(s, '', C_PURPLE)

add_text(s, 'O que e: coordenador analitico E estrategico que le indicadores e CORRIGE ROTA — nao apenas observa.',
         Inches(0.4), Inches(1.3), Inches(12), Inches(0.6),
         font_size=Pt(14), font_color=C_DARK)

add_text(s, 'Perfil necessario:', Inches(0.4), Inches(2.0), Inches(6.0), Inches(0.4),
         font_size=Pt(13), font_color=C_DARK, bold=True)
bullet_block(s, [
    ('[OK]  Le indicadores e age sobre eles',
     {'color': C_GREEN, 'bold': True}),
    ('[OK]  Conhece o ambiente de varejo',
     {'color': C_GREEN, 'bold': True}),
    ('[OK]  Analitico + estrategico (nao so tecnico)',
     {'color': C_GREEN, 'bold': True}),
    ('[RISCO]  "Se bobear, vira central de autopsia"',
     {'color': C_RED, 'bold': True}),
], Inches(0.4), Inches(2.45), Inches(6.0), Inches(2.2),
font_size=Pt(13), color=C_DARK)

add_rect(s, Inches(6.8), Inches(1.9), Inches(6.15), Inches(3.2), fill=C_PU_L)
add_text(s, 'CONDICAO PRE-REQUISITO INEGOCIAVEL:', Inches(6.9), Inches(1.95),
         Inches(5.9), Inches(0.45), font_size=Pt(12), font_color=C_PURPLE, bold=True)
add_text(s, '"A maquina de indicadores tem que estar PRONTA para o piloto. Se ele tiver que fazer a sintonia do motor, nao da."',
         Inches(6.9), Inches(2.45), Inches(5.9), Inches(1.5),
         font_size=Pt(13), font_color=C_DARK)
add_text(s, 'Contratar o Piloto SO DEPOIS que o dashboard existir.',
         Inches(6.9), Inches(4.1), Inches(5.9), Inches(0.7),
         font_size=Pt(14), font_color=C_RED, bold=True)


# [27] CENTRAL DE ANALISE: 4 NIVEIS DE MONITORAMENTO
s = new_slide(prs)
slide_bg(s)
header_bar(s, 'CENTRAL DE ANALISE — 4 NIVEIS DE MONITORAMENTO', bg=C_PURPLE)
footer(s)

headers27 = ['NIVEL', 'OBJETO DE ANALISE', 'METRICAS PRINCIPAIS']
rows27 = [
    ['N1', 'Rede', 'Venda total, ruptura, absenteismo'],
    ['N2', 'Lojas da rede', 'Performance por loja'],
    ['N3', 'Fornecedor na rede', 'Venda, ruptura comercial'],
    ['N4', 'Fornecedor x Lojas', 'Cruzamento de efetividade'],
]
table_slide(s, headers27, rows27,
            Inches(0.3), Inches(1.3), Inches(12.73), Inches(3.2),
            hdr_color=C_PURPLE)

add_rect(s, Inches(0.3), Inches(4.7), Inches(12.73), Inches(1.5), fill=C_PU_L)
add_text(s, 'HIERARQUIA DE VISAO: N1 → N2 → N3 → N4',
         Inches(0.5), Inches(4.75), Inches(12.3), Inches(0.45),
         font_size=Pt(14), font_color=C_PURPLE, bold=True)
add_text(s, 'O Piloto parte de N1 para identificar qual rede esta com problema, depois afunila ate N4 para encontrar o cruzamento especifico que precisa de acao.',
         Inches(0.5), Inches(5.22), Inches(12.3), Inches(0.85),
         font_size=Pt(12), font_color=C_DARK)


# [28] CENTRAL DE ANALISE: FREQUENCIA DE ACAO
s = new_slide(prs)
slide_bg(s)
header_bar(s, 'CENTRAL DE ANALISE — FREQUENCIA DE ACAO', bg=C_PURPLE)
footer(s)

for bx, ttl, cor, bcor, items in [
    (Inches(0.35), 'DIARIA', C_RED, C_RD_L,
     ['Farol vermelho detectado = atua IMEDIATAMENTE',
      'Exemplo: promotor faltou → reposicao no mesmo dia',
      'Decisao rapida — sem esperar relatorio semanal']),
    (Inches(4.7), 'SEMANAL', C_BLUE, C_BL_L,
     ['Revisao por projeto',
      'Acoes de medio prazo',
      'Report para Head RG: horas, absenteismo, mudancas sistematica']),
    (Inches(9.05), 'MENSAL', C_PURPLE, C_PU_L,
     ['Consolida resultados do periodo',
      'Entrada para Prestacao de Contas',
      'Alimenta Financeiro (4 apuracoes)']),
]:
    colored_card(s, bx, Inches(1.3), Inches(4.1), Inches(5.8),
                 ttl, items, cor, bcor)


# [29] CENTRAL DE ANALISE: TIPOS DE ACAO POR URGENCIA
s = new_slide(prs)
slide_bg(s)
header_bar(s, 'CENTRAL DE ANALISE — TIPOS DE ACAO POR URGENCIA', bg=C_PURPLE)
footer(s)

headers29 = ['TIPO', 'GATILHO', 'ACAO']
rows29 = [
    ['IMEDIATA', 'Promotor faltou', 'Reposicao no mesmo dia'],
    ['MEDIO PRAZO', 'Fornecedor em queda de resultados', 'Ampliar atendimento no proximo ciclo'],
    ['ESTRUTURADA', 'Problema sistemico / tendencia negativa', 'Revisao completa + redefinicao de tendencia'],
]
rc29 = [C_RD_L, C_OR_L, C_BL_L]
table_slide(s, headers29, rows29,
            Inches(0.3), Inches(1.3), Inches(12.73), Inches(2.5),
            hdr_color=C_PURPLE, row_colors=rc29)

add_rect(s, Inches(0.3), Inches(4.0), Inches(12.73), Inches(2.8), fill=C_GR_L)
add_text(s, 'PRINCIPIO DE ACAO DO PILOTO:', Inches(0.5), Inches(4.08),
         Inches(12.3), Inches(0.45), font_size=Pt(13), font_color=C_GREEN, bold=True)
add_text(s, '"Nao e s6 observar — e CORRIGIR A ROTA. Um piloto que so ve o aviao cair nao e um piloto."',
         Inches(0.5), Inches(4.55), Inches(12.3), Inches(0.75),
         font_size=Pt(14), font_color=C_DARK, bold=True)
add_text(s, 'A Central de Analise e o operador que fecha o ciclo: detecta, age e presta contas. E o elo entre o campo (promotor) e a diretoria (Head RG + Fornecedor).',
         Inches(0.5), Inches(5.35), Inches(12.3), Inches(1.3),
         font_size=Pt(12), font_color=C_DARK)


# [30] PRESTACAO DE CONTAS: PARA A REDE
s = new_slide(prs)
slide_bg(s)
header_bar(s, 'PRESTACAO DE CONTAS — PARA A REDE', bg=C_GREEN)
footer(s)
section_divider(s, '', C_GREEN)

add_text(s, '3 Visoes obrigatorias:', Inches(0.4), Inches(1.3), Inches(12), Inches(0.4),
         font_size=Pt(15), font_color=C_DARK, bold=True)
for i, (num, ttl, det) in enumerate([
    ('1', 'VISAO GERAL do projeto', 'Visao consolidada da rede — total de horas, fornecedores, performance global'),
    ('2', 'POR LOJA', 'Performance individual de cada ponto de venda — identifica lojas abaixo do esperado'),
    ('3', 'POR FORNECEDOR', 'Resultado de cada fornecedor na rede — base para renovacao ou cancelamento'),
]):
    add_rect(s, Inches(0.35), Inches(1.8 + i * 1.4), Inches(12.73), Inches(1.25), fill=C_GR_L)
    add_rect(s, Inches(0.35), Inches(1.8 + i * 1.4), Inches(0.5), Inches(1.25), fill=C_GREEN)
    add_text(s, num, Inches(0.35), Inches(1.8 + i*1.4), Inches(0.5), Inches(1.25),
             font_size=Pt(22), font_color=C_WHITE, bold=True, align=PP_ALIGN.CENTER)
    add_text(s, ttl, Inches(0.95), Inches(1.85 + i * 1.4), Inches(11.8), Inches(0.4),
             font_size=Pt(13), font_color=C_GREEN, bold=True)
    add_text(s, det, Inches(0.95), Inches(2.25 + i * 1.4), Inches(11.8), Inches(0.55),
             font_size=Pt(12), font_color=C_DARK)

add_rect(s, Inches(0.3), Inches(6.0), Inches(12.73), Inches(0.9), fill=C_RD_L)
add_text(s, '[STATUS]  Frequencia: mensal  |  Ritual Head RG x Diretor Comercial da rede  |  [NAO DEFINIDO] Responsavel: Mariliana (IC)',
         Inches(0.5), Inches(6.1), Inches(12.3), Inches(0.7),
         font_size=Pt(12), font_color=C_RED, bold=True)


# [31] PRESTACAO DE CONTAS: PARA FORNECEDORES
s = new_slide(prs)
slide_bg(s)
header_bar(s, 'PRESTACAO DE CONTAS — PARA FORNECEDORES', bg=C_GREEN)
footer(s)
section_divider(s, '', C_GREEN)

for bx, ttl, cor, bcor, items in [
    (Inches(0.35), 'GRANDES FORNECEDORES\n(80% faturamento / 20% quantidade)',
     C_ORANGE, C_OR_L,
     ['Formato: Reuniao presencial',
      'Conteudo: Book com resultados + evidencias (fotos de campo)',
      'Frequencia: mensal',
      'Ritual: Head RG + Fornecedor + K-Account']),
    (Inches(6.85), 'PEQUENOS FORNECEDORES\n(20% faturamento / 80% quantidade)',
     C_BLUE, C_BL_L,
     ['Formato: Book automatizado',
      'Disparo: mensal, SEM interacao humana',
      'Objetivo: escalar sem custo de relacionamento',
      'Frequencia: mensal automatico']),
]:
    colored_card(s, bx, Inches(1.3), Inches(6.0), Inches(5.8),
                 ttl, items, cor, bcor)


# [32] FINANCEIRO: 4 APURACOES MENSAIS
s = new_slide(prs)
slide_bg(s)
header_bar(s, 'FINANCEIRO — 4 APURACOES MENSAIS', bg=C_DARK)
footer(s)

headers32 = ['#', 'APURACAO', 'DETALHE']
rows32 = [
    ['1', 'Resultados', 'Venda realizada vs. contratada (arrecadacao vs. despesas)'],
    ['2', 'Gatilhos', 'Bonificacoes e penalidades com fornecedores'],
    ['3', 'Abatimentos nas NFs de agencia', 'Descontos nas notas de agencia (promotor que faltou + abatimentos rede)'],
    ['4', 'Carta Mensal ao Fornecedor', 'Confirma valor a descontar + preve gatilhos do proximo periodo. Acompanha: book + fotos + performance'],
]
table_slide(s, headers32, rows32,
            Inches(0.3), Inches(1.3), Inches(12.73), Inches(3.5),
            hdr_color=C_DARK)

add_rect(s, Inches(0.3), Inches(5.0), Inches(12.73), Inches(0.75), fill=C_OR_L)
add_text(s, 'Nota: Financeiro MOB inclui o numero na prestacao de contas do fornecedor para nao gerar duvidas com a rede.',
         Inches(0.5), Inches(5.08), Inches(12.3), Inches(0.6),
         font_size=Pt(13), font_color=C_ORANGE, bold=True)


# [33] FLUXO COMPLETO OPERACIONAL (imagem)
s = new_slide(prs)
slide_bg(s)
header_bar(s, 'FLUXO COMPLETO — PROCESSO OPERACIONAL', bg=C_GREEN)
footer(s)
add_image_slide(s, IMG_FLUXO_OP, top=Inches(1.22), height=Inches(5.75))


# ════════════════════════════════════════════════════════════════════════════════
# BLOCO F — PAPEIS E RESPONSABILIDADES (Slides 34–35)
# ════════════════════════════════════════════════════════════════════════════════

# [34] PAPEIS: ATIVIDADES DE GESTAO
s = new_slide(prs)
slide_bg(s)
header_bar(s, 'PAPEIS — ATIVIDADES DE GESTAO', bg=C_DARK)
footer(s)

for bx, ttl, cor, bcor, items in [
    (Inches(0.35), 'HEAD RG 2.0', C_DARK, C_BL_L,
     ['Gestao geral do projeto',
      'Reuniao com Diretor Comercial das redes',
      'Responsavel pelo numero final']),
    (Inches(4.7), 'COORD. IBI — Mariliana', C_PURPLE, C_PU_L,
     ['Aloca leads Nacional vs. Regional [VAGO]',
      'Controla BI Comercial da MOB',
      'Define KPIs e rituais [A CRIAR]']),
    (Inches(9.05), 'OPERACIONAL', C_GREEN, C_GR_L,
     ['Gestao dos tempos real vs. contratado',
      'Abatimentos de agencia',
      'KPIs de gestao operacional']),
]:
    colored_card(s, bx, Inches(1.3), Inches(4.1), Inches(5.8),
                 ttl, items, cor, bcor)


# [35] PAPEIS: ATIVIDADES DE EXECUCAO
s = new_slide(prs)
slide_bg(s)
header_bar(s, 'PAPEIS — ATIVIDADES DE EXECUCAO', bg=C_DARK)
footer(s)

headers35 = ['PAPEL', 'RESPONSABILIDADES', 'FERRAMENTAS', 'STATUS']
rows35 = [
    ['Gestor Nacional', 'Negociacoes nacionais · Coord. K-Account · Dono do numero', 'HubSpot', '[OK]'],
    ['K-Account Dedicado', 'Relacionamento Ponto Focal · Negociacao local', 'HubSpot', '[OK]'],
    ['K-Account Compartilhado', 'Mesmo + multiplas redes', 'HubSpot', '[OK]'],
    ['Op. Gestao Promotor', 'Monitora + treina MobConnect · Controla tempo + abatimentos', 'MobConnect', '[OK]'],
    ['Op. Sistematica', 'Setup inicial + ajustes especiais', 'Sistematica RG', '[MANUAL]'],
    ['Central de Analise (Piloto)', 'Monitora indicadores · Corrige rota · Presta contas', 'Dashboard', '[A CONTRATAR]'],
    ['Financeiro', '4 apuracoes mensais + carta mensal', 'Planilha', '[MANUAL]'],
]
rc35 = [C_BL_L if i%2==0 else C_WHITE for i in range(len(rows35))]
table_slide(s, headers35, rows35,
            Inches(0.3), Inches(1.3), Inches(12.73), Inches(5.5),
            hdr_color=C_DARK, row_colors=rc35)


# ════════════════════════════════════════════════════════════════════════════════
# BLOCO G — FERRAMENTAS (Slide 36)
# ════════════════════════════════════════════════════════════════════════════════

# [36] FERRAMENTAS POR AREA
s = new_slide(prs)
slide_bg(s)
header_bar(s, 'FERRAMENTAS POR AREA — STATUS ATUAL', bg=C_BLUE)
footer(s)

headers36 = ['AREA', 'FERRAMENTA', 'STATUS', 'OBSERVACAO']
rows36 = [
    ['Comercial', 'HubSpot', '[OK] Ativo', 'Precisa novas etapas (rituais)'],
    ['Int. Comercial', 'BI + HubSpot', '[GAP] Parcial', 'BI existe mas nao alimenta dashboards'],
    ['Operacional', 'Sistematica RG', '[GAP] Manual', 'Parametrizacao manual — precisa automacao'],
    ['Operacional', 'MobConnect', '[OK] Ativo', 'Plataforma de atividades para promotores'],
    ['Operacional', 'MobControl', '[OK] Ativo', 'Captura dados campo - Integracao rede-MOB'],
    ['Gestao / Analise', 'Dashboard de indicadores', '[CRITICO] NAO EXISTE', 'Pre-requisito para contratar o Piloto'],
    ['Financeiro', 'Planilha manual', '[GAP] Manual', 'Precisa sistematica e rituais definidos'],
]
rc36 = []
for r in rows36:
    if '[CRITICO]' in r[2]: rc36.append(C_RD_L)
    elif '[GAP]' in r[2]: rc36.append(C_YL_L)
    else: rc36.append(C_GR_L)
table_slide(s, headers36, rows36,
            Inches(0.3), Inches(1.3), Inches(12.73), Inches(5.5),
            hdr_color=C_BLUE, row_colors=rc36)


# ════════════════════════════════════════════════════════════════════════════════
# BLOCO H — GARGALOS (Slide 37)
# ════════════════════════════════════════════════════════════════════════════════

# [37] 8 GARGALOS CRITICOS
s = new_slide(prs)
slide_bg(s)
header_bar(s, '8 GARGALOS CRITICOS IDENTIFICADOS', bg=C_RED)
footer(s)

headers37 = ['#', 'GARGALO', 'IMPACTO', 'PRIORIDADE']
rows37 = [
    ['1', 'Sistematica nao automatizada', 'Horas distribuidas manualmente — intervencao diaria', 'ALTA'],
    ['2', 'Dashboard de indicadores inexistente', 'Piloto sem "maquina pronta" — nao pode ser contratado', 'ALTA'],
    ['3', 'Rituais da rede fora do HubSpot', 'Sem rastreabilidade — informacao na cabeca das pessoas', 'ALTA'],
    ['4', 'Coord. IBI sem papel definido', 'Ninguem aloca leads Nacional/Regional', 'ALTA'],
    ['5', 'BI do RG nao alimenta dashboards oper.', '"Deveria ser essa coisa na cara" — nao esta', 'MEDIA'],
    ['6', 'Ritual retorno negociador Big Box', 'Modelo C sem rastreabilidade nenhuma', 'ALTA'],
    ['7', 'Processos nao documentados por etapa', 'Estrutura modela para pessoa — quebra quando ela sai', 'ALTA'],
    ['8', 'Sistematica operacional profunda em aberto', 'Nova sessao com Marcelo necessaria', 'ABERTO'],
]
rc37 = [C_RD_L if r[3]=='ALTA' else (C_OR_L if r[3]=='MEDIA' else C_BL_L) for r in rows37]
table_slide(s, headers37, rows37,
            Inches(0.3), Inches(1.3), Inches(12.73), Inches(5.5),
            hdr_color=C_RED, row_colors=rc37)


# ════════════════════════════════════════════════════════════════════════════════
# BLOCO I — PROXIMAS ACOES (Slide 38)
# ════════════════════════════════════════════════════════════════════════════════

# [38] 10 PROXIMAS ACOES
s = new_slide(prs)
slide_bg(s)
header_bar(s, '10 PROXIMAS ACOES', bg=C_DARK)
footer(s)

headers38 = ['#', 'ACAO', 'RESPONSAVEL', 'URGENCIA']
rows38 = [
    ['1', 'Definir rituais Gestor Nacional + K-Accounts (semanal e mensal)', 'Mariliana IC', 'ALTA'],
    ['2', 'Criar etapa de rituais no funil HubSpot', 'Mariliana + equipe', 'ALTA'],
    ['3', 'Definir ritual retorno negociador Big Box (Modelo C)', 'Mariliana IC', 'ALTA'],
    ['4', 'Definir KPIs de sucesso das negociacoes por rede', 'Mariliana IC', 'ALTA'],
    ['5', 'Ajustar funil HubSpot (separar Nacional e Regional)', 'Mariliana IC', 'MEDIA'],
    ['6', 'Automatizar calculo sistematica dentro do HubSpot', 'Operacoes', 'MEDIA'],
    ['7', 'Construir dashboard de indicadores (pre-req. antes de contratar Piloto)', 'IC / BI', 'MEDIA'],
    ['8', 'Definir perfil Coord. de Analise (analitico + estrategico + varejo)', 'Marcelo', 'MEDIA'],
    ['9', 'Ajustar BI do RG para alimentar visao operacional', 'TI / BI', 'MEDIA'],
    ['10', 'Destrinchar sistematica operacional profunda — NOVA SESSAO necessaria', 'Marcelo + equipe', 'ABERTO'],
]
rc38 = [C_RD_L if r[3]=='ALTA' else (C_OR_L if r[3]=='MEDIA' else C_BL_L) for r in rows38]
table_slide(s, headers38, rows38,
            Inches(0.3), Inches(1.3), Inches(12.73), Inches(5.9),
            hdr_color=C_DARK, row_colors=rc38)


# ════════════════════════════════════════════════════════════════════════════════
# BLOCO J — METRICAS E ENCERRAMENTO (Slides 39–40)
# ════════════════════════════════════════════════════════════════════════════════

# [39] EQUACAO DO SUCESSO + 6 KPIs
s = new_slide(prs)
slide_bg(s)
header_bar(s, 'EQUACAO DO SUCESSO + 6 KPIs A CONSTRUIR', bg=C_DARK)
footer(s)

add_rect(s, Inches(1.0), Inches(1.3), Inches(11.0), Inches(1.5), fill=C_DARK)
add_text(s, 'SUCESSO  =  Mais venda em unidades  +  Menor ruptura operacional',
         Inches(1.1), Inches(1.38), Inches(10.8), Inches(0.65),
         font_size=Pt(18), font_color=C_ORANGE, bold=True, align=PP_ALIGN.CENTER)
add_text(s, 'DEFLATORS:  Absenteismo do promotor  +  Ruptura comercial',
         Inches(1.1), Inches(2.0), Inches(10.8), Inches(0.65),
         font_size=Pt(14), font_color=C_WHITE, align=PP_ALIGN.CENTER)

headers39 = ['KPI', 'OBJETO', 'FREQ.', 'AREA']
rows39 = [
    ['Horas vendidas vs. entregues (por rede)', 'Sistematica', 'Semanal', 'Operacional'],
    ['Indice absenteismo (pontual e recorrente)', 'Promotores', 'Diario/Semanal', 'Operacional'],
    ['Ruptura operacional por loja', 'Campo', 'Semanal', 'Central de Analise'],
    ['Venda em unidades por forn. x loja', 'Campo', 'Mensal', 'Central de Analise'],
    ['Taxa de cumprimento da sistematica', 'Sistematica', 'Semanal', 'Operacional'],
    ['Efetividade de negociacao (qualif./total)', 'Comercial', 'Mensal', 'IC'],
]
table_slide(s, headers39, rows39,
            Inches(0.3), Inches(2.9), Inches(12.73), Inches(4.0),
            hdr_color=C_DARK)


# [40] ENCERRAMENTO
s = new_slide(prs)
add_rect(s, Inches(0), Inches(0), SW, SH, fill=C_DARK)
add_rect(s, Inches(0), Inches(3.0), SW, Inches(0.08), fill=C_ORANGE)

add_text(s, 'O QUE FICOU EM ABERTO', Inches(0.6), Inches(0.4), Inches(12), Inches(0.6),
         font_size=Pt(20), font_color=C_ORANGE, bold=True)

for i, t in enumerate([
    '→ Discussao travou na sistematica operacional profunda',
    '→ Como automatizar, quem intervem e quando',
    '→ NOVA SESSAO COM MARCELO AGENDADA',
]):
    add_text(s, t, Inches(0.6), Inches(1.0 + i * 0.52), Inches(12), Inches(0.48),
             font_size=Pt(14), font_color=C_WHITE)

add_text(s, 'PRIORIDADE IMEDIATA', Inches(0.6), Inches(2.55), Inches(12), Inches(0.45),
         font_size=Pt(16), font_color=C_ORANGE, bold=True)
add_text(s, 'Bloco comercial vem PRIMEIRO: rituais + KPIs + HubSpot antes de qualquer automacao operacional.',
         Inches(0.6), Inches(2.95), Inches(12), Inches(0.55),
         font_size=Pt(13), font_color=C_WHITE)

add_rect(s, Inches(0.3), Inches(3.6), Inches(12.73), Inches(1.5), fill=rgb('#0F2547'))
add_text(s, 'REGRA DE OURO FINAL:', Inches(0.5), Inches(3.65), Inches(12.3), Inches(0.45),
         font_size=Pt(13), font_color=C_ORANGE, bold=True)
add_text(s, '"Quando a lista target for gerada, uma parte vai para o Gestor Nacional e outra para o Regional. Essa divisao precisa de um coordenador alocando — HOJE NINGUEM FAZ ISSO."',
         Inches(0.5), Inches(4.1), Inches(12.3), Inches(0.9),
         font_size=Pt(14), font_color=C_WHITE)

add_text(s, 'Proxima revisao: apos sessao com Marcelo sobre sistematica operacional.',
         Inches(0.6), Inches(5.3), Inches(12), Inches(0.5),
         font_size=Pt(14), font_color=rgb('#7A9CC8'))

add_text(s, 'Mob2Con  |  RG 2.0  |  40 Slides  |  Reuniao Operacional 26/05/2026',
         Inches(0.6), Inches(6.8), Inches(12), Inches(0.45),
         font_size=Pt(11), font_color=rgb('#3A5577'), align=PP_ALIGN.CENTER)

# ── SALVAR ────────────────────────────────────────────────────────────────────
out = os.path.join(base_dir, 'RG2_Apresentacao_Completa.pptx')
prs.save(out)
print(f'[OK] Salvo: {out}')
print(f'     Total de slides: {len(prs.slides)}')
