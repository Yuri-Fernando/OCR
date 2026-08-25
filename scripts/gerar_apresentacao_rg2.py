"""
gerar_apresentacao_rg2.py
Gera RG20_Apresentacao_Mob2Con.pptx a partir do apresentacao.md
Usa python-pptx para criar slides com organograma, fluxos, tabelas e design profissional.
"""

from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.enum.shapes import MSO_AUTO_SHAPE_TYPE

# ── PALETA MOB2CON ─────────────────────────────────────────────────────────────
C_DARK   = RGBColor(0x1B, 0x3A, 0x6B)
C_BLUE   = RGBColor(0x2D, 0x6B, 0xB8)
C_ORANGE = RGBColor(0xE8, 0x76, 0x2E)
C_GREEN  = RGBColor(0x27, 0xAE, 0x60)
C_RED    = RGBColor(0xC0, 0x39, 0x2B)
C_YELLOW = RGBColor(0xF1, 0xC4, 0x0F)
C_LGREY  = RGBColor(0xF0, 0xF2, 0xF5)
C_MGREY  = RGBColor(0x95, 0xA5, 0xA6)
C_WHITE  = RGBColor(0xFF, 0xFF, 0xFF)
C_TEXT   = RGBColor(0x2C, 0x3E, 0x50)

W = Inches(13.333)
H = Inches(7.5)
RECT  = MSO_AUTO_SHAPE_TYPE.ROUNDED_RECTANGLE
RRECT = MSO_AUTO_SHAPE_TYPE.RECTANGLE
DIAM  = MSO_AUTO_SHAPE_TYPE.DIAMOND

# ── HELPERS ────────────────────────────────────────────────────────────────────

def new_prs():
    prs = Presentation()
    prs.slide_width  = W
    prs.slide_height = H
    return prs

def blank_slide(prs):
    return prs.slides.add_slide(prs.slide_layouts[6])

def add_rect(slide, l, t, w, h, fill=None, border_color=None,
             border_pt=1.5, shape_type=RECT):
    sh = slide.shapes.add_shape(shape_type, Inches(l), Inches(t), Inches(w), Inches(h))
    if fill:
        sh.fill.solid(); sh.fill.fore_color.rgb = fill
    else:
        sh.fill.background()
    if border_color:
        sh.line.color.rgb = border_color
        sh.line.width = Pt(border_pt)
    else:
        sh.line.fill.background()
    return sh

def add_box(slide, l, t, w, h, text, fill, fg=C_WHITE, size=11,
            bold=True, align=PP_ALIGN.CENTER, wrap=True, shape_type=RECT):
    sh = add_rect(slide, l, t, w, h, fill=fill, shape_type=shape_type)
    tf = sh.text_frame
    tf.word_wrap = wrap
    p  = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.size  = Pt(size)
    run.font.bold  = bold
    run.font.color.rgb = fg
    return sh

def add_text(slide, l, t, w, h, text, color=C_TEXT, size=12,
             bold=False, align=PP_ALIGN.LEFT, italic=False, wrap=True):
    tb = slide.shapes.add_textbox(Inches(l), Inches(t), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = wrap
    lines = text.split('\n')
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        run = p.add_run()
        run.text = line
        run.font.size   = Pt(size)
        run.font.bold   = bold
        run.font.italic = italic
        run.font.color.rgb = color
    return tb

def add_bullets(slide, l, t, w, h, items, color=C_TEXT, size=12,
                bold_first=False, bullet='•', indent=0):
    tb = slide.shapes.add_textbox(Inches(l), Inches(t), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.LEFT
        run = p.add_run()
        prefix = '  ' * indent + bullet + ' '
        run.text = prefix + item
        run.font.size  = Pt(size)
        run.font.bold  = bold_first and i == 0
        run.font.color.rgb = color
    return tb

def add_line(slide, x1, y1, x2, y2, color=C_MGREY, width_pt=1.5):
    try:
        cxn = slide.shapes.add_connector(1, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
        cxn.line.color.rgb = color
        cxn.line.width = Pt(width_pt)
        return cxn
    except Exception:
        return None

def title_bar(slide, title, tag=None, subtitle=None):
    add_rect(slide, 0, 0, 13.333, 0.72, fill=C_DARK, shape_type=RRECT)
    add_rect(slide, 0, 0.67, 13.333, 0.08, fill=C_ORANGE, shape_type=RRECT)
    add_text(slide, 0.35, 0.1, 10, 0.55, title, color=C_WHITE, size=22, bold=True)
    if tag:
        add_box(slide, 11.2, 0.12, 1.9, 0.45, tag, fill=C_ORANGE, size=11, bold=True)
    if subtitle:
        add_text(slide, 0.35, 0.52, 10, 0.22, subtitle, color=C_MGREY, size=10, italic=True)

def footer(slide, txt='Mob2Con  |  RG 2.0  |  26/05/2026  |  Confidencial'):
    add_rect(slide, 0, 7.3, 13.333, 0.2, fill=C_DARK, shape_type=RRECT)
    add_text(slide, 0.3, 7.31, 12, 0.18, txt, color=C_MGREY, size=8)

def slide_bg(slide, color=C_LGREY):
    add_rect(slide, 0, 0, 13.333, 7.5, fill=color, shape_type=RRECT)

# ── TABELA SIMPLES ─────────────────────────────────────────────────────────────

def add_table(slide, l, t, w, h, headers, rows,
              header_fill=C_DARK, header_fg=C_WHITE,
              row_fills=(C_WHITE, C_LGREY), font_size=10):
    cols = len(headers)
    total_rows = 1 + len(rows)
    tbl = slide.shapes.add_table(total_rows, cols,
                                  Inches(l), Inches(t), Inches(w), Inches(h)).table
    col_w = Inches(w / cols)
    for c in range(cols):
        tbl.columns[c].width = col_w

    def set_cell(r, c, text, fill, fg, bold=False, sz=font_size, al=PP_ALIGN.CENTER):
        cell = tbl.cell(r, c)
        cell.fill.solid(); cell.fill.fore_color.rgb = fill
        p = cell.text_frame.paragraphs[0]
        p.alignment = al
        run = p.add_run()
        run.text = str(text)
        run.font.size  = Pt(sz)
        run.font.bold  = bold
        run.font.color.rgb = fg

    for c, h_txt in enumerate(headers):
        set_cell(0, c, h_txt, header_fill, header_fg, bold=True)
    for r, row in enumerate(rows):
        f = row_fills[r % 2]
        for c, val in enumerate(row):
            al = PP_ALIGN.LEFT if c == 0 else PP_ALIGN.CENTER
            set_cell(r + 1, c, val, f, C_TEXT, al=al)
    return tbl

# ──────────────────────────────────────────────────────────────────────────────
#  SLIDES
# ──────────────────────────────────────────────────────────────────────────────

def slide_capa(prs):
    s = blank_slide(prs)
    add_rect(s, 0, 0, 13.333, 7.5, fill=C_DARK, shape_type=RRECT)
    add_rect(s, 0, 0, 0.5, 7.5, fill=C_ORANGE, shape_type=RRECT)
    add_rect(s, 0.5, 5.6, 12.833, 0.08, fill=C_ORANGE, shape_type=RRECT)

    add_text(s, 1.2, 0.6, 11, 0.7, 'MOB2CON', color=C_ORANGE, size=18, bold=True)
    add_text(s, 1.2, 1.3, 11, 1.5, 'RG 2.0\nMapeamento Completo\nde Processos',
             color=C_WHITE, size=42, bold=True)
    add_text(s, 1.2, 3.8, 11, 0.45,
             'Processo Comercial · Processo Operacional · Organograma · KPIs · Gargalos',
             color=C_MGREY, size=14, italic=True)
    add_text(s, 1.2, 4.5, 11, 0.4,
             'Reunião Operacional  |  26/05/2026  |  Marcelo · Mari · Wayand',
             color=C_MGREY, size=12)

    add_box(s, 1.2, 5.8, 2.5, 0.5, 'Confidencial', fill=C_ORANGE, size=13, bold=True)
    add_box(s, 4.0, 5.8, 4.0, 0.5,
            'Documento gerado por OCR5 + Presentation Maker',
            fill=RGBColor(0x25, 0x50, 0x90), fg=C_LGREY, size=10, bold=False)

def slide_agenda(prs):
    s = blank_slide(prs)
    slide_bg(s)
    title_bar(s, 'Agenda', tag='Índice')
    footer(s)

    temas = [
        ('01', 'Diagnóstico e Filosofia',        C_DARK),
        ('02', 'Organograma RG 2.0',              C_DARK),
        ('03', 'Processo Comercial',              C_BLUE),
        ('04', 'Processo Operacional',            C_BLUE),
        ('05', 'Central de Análise (Radar)',      C_BLUE),
        ('06', 'Prestação de Contas e Financeiro',C_BLUE),
        ('07', 'Tabela de Papéis e Ferramentas',  C_DARK),
        ('08', 'Gargalos Críticos',               C_RED),
        ('09', 'Próximas Ações',                  C_ORANGE),
        ('10', 'KPIs e Métricas de Sucesso',      C_GREEN),
    ]

    col_w, col_gap = 5.9, 0.3
    row_h, row_gap = 0.54, 0.08
    top_start = 0.9

    for i, (num, tema, cor) in enumerate(temas):
        col = i % 2
        row = i // 2
        l = 0.3 + col * (col_w + col_gap)
        t = top_start + row * (row_h + row_gap)
        add_rect(s, l, t, 0.55, row_h, fill=cor, shape_type=RRECT)
        add_text(s, l + 0.02, t + 0.08, 0.5, row_h - 0.1,
                 num, color=C_WHITE, size=16, bold=True, align=PP_ALIGN.CENTER)
        add_rect(s, l + 0.58, t, col_w - 0.58, row_h,
                 fill=C_WHITE, border_color=C_LGREY, border_pt=1, shape_type=RRECT)
        add_text(s, l + 0.72, t + 0.1, col_w - 0.8, row_h - 0.15,
                 tema, color=C_TEXT, size=13, bold=False)

def slide_diagnostico(prs):
    s = blank_slide(prs)
    slide_bg(s)
    title_bar(s, 'Diagnóstico e Filosofia', tag='01')
    footer(s)

    add_rect(s, 0.3, 0.9, 12.7, 1.5, fill=C_DARK, border_color=C_ORANGE,
             border_pt=2, shape_type=RECT)
    add_text(s, 0.6, 0.95, 12.2, 1.3,
             '"Não evoluímos em processos, nem em ferramentas e muito\n'
             'menos em pessoas para fazer as atividades de forma eficiente."',
             color=C_WHITE, size=15, italic=True)
    add_rect(s, 9.5, 2.25, 3.5, 0.3, fill=C_ORANGE, shape_type=RRECT)
    add_text(s, 9.6, 2.27, 3.3, 0.28, '— Marcelo, 26/05/2026',
             color=C_WHITE, size=10, bold=False)

    add_rect(s, 0.3, 2.7, 12.7, 0.38, fill=C_BLUE, shape_type=RRECT)
    add_text(s, 0.5, 2.73, 12, 0.32,
             'PRINCÍPIO FUNDANTE:  O processo não é pessoa.',
             color=C_WHITE, size=14, bold=True)

    add_text(s, 0.5, 3.2, 12.2, 0.25,
             'Escrevemos o processo primeiro · depois buscamos quem se encaixa · nunca o contrário.',
             color=C_TEXT, size=11, italic=True)

    boxes = [
        (C_BLUE,   'GATILHO\nReal',
                   'Cliente de ~R$30k/mês\nsem atendimento adequado\npor falta de estrutura'),
        (C_ORANGE, 'ESCOPO\nDa Reunião',
                   'Definir processos comerciais\ne operacionais do RG 2.0\ndesde o início'),
        (C_GREEN,  'RESULTADO\nEsperado',
                   'Processos documentados\nantes de definir\na estrutura de pessoas'),
        (C_DARK,   'REGRA\nde Ouro',
                   'Lista Target gerada →\ncoordena divisão Nacional\nvs Regional'),
    ]

    bw = 2.95; bg = 0.28
    for i, (cor, titulo, corpo) in enumerate(boxes):
        l = 0.3 + i * (bw + bg)
        add_rect(s, l, 3.6, bw, 0.42, fill=cor, shape_type=RRECT)
        add_text(s, l + 0.1, 3.63, bw - 0.15, 0.35,
                 titulo, color=C_WHITE, size=11, bold=True)
        add_rect(s, l, 4.02, bw, 2.4,
                 fill=C_WHITE, border_color=cor, border_pt=1.5, shape_type=RRECT)
        add_text(s, l + 0.12, 4.1, bw - 0.2, 2.3,
                 corpo, color=C_TEXT, size=11)

def slide_organograma(prs):
    s = blank_slide(prs)
    slide_bg(s)
    title_bar(s, 'Estrutura Organizacional — Organograma RG 2.0', tag='02')
    footer(s)

    bw, bh = 2.5, 0.48
    gap_h, gap_v = 0.25, 0.45

    # ── L0: HEAD ──
    hx, hy = (13.333 - bw) / 2, 0.88
    add_box(s, hx, hy, bw, bh, 'HEAD RG 2.0', fill=C_DARK, size=13, bold=True)

    # ── L1: 3 pilares ──
    pilares = [
        ('COMERCIAL',              C_BLUE,   1.1),
        ('INTELIGÊNCIA\nCOMERCIAL (IC)', C_ORANGE, 5.42),
        ('OPERACIONAL',            C_GREEN,  9.7),
    ]
    l1_y = hy + bh + gap_v
    l1_bw = 3.3

    for nome, cor, lx in pilares:
        add_box(s, lx, l1_y, l1_bw, bh, nome, fill=cor, size=12, bold=True)
        cx_parent = hx + bw / 2
        cx_child  = lx + l1_bw / 2
        add_line(s, cx_parent, hy + bh,
                 cx_parent, hy + bh + gap_v * 0.4, color=C_DARK, width_pt=1.5)
        add_line(s, cx_parent, hy + bh + gap_v * 0.4,
                 cx_child,  hy + bh + gap_v * 0.4, color=C_DARK, width_pt=1.5)
        add_line(s, cx_child, hy + bh + gap_v * 0.4,
                 cx_child, l1_y, color=C_DARK, width_pt=1.5)

    # ── L2 — COMERCIAL filhos ──
    l2_y = l1_y + bh + gap_v * 0.8
    filhos_com = [
        ('Gestor Grandes\nContas (Nacional)',  C_BLUE,  0.15),
        ('Key Account\nDedicado (Regional)',   C_BLUE,  2.15),
        ('Key Account\nCompartilhado (Reg.)',  C_BLUE,  4.15),
    ]
    cbw = 1.85
    for nome, cor, lx in filhos_com:
        add_box(s, lx, l2_y, cbw, bh + 0.1, nome, fill=cor, fg=C_WHITE, size=9, bold=False)
        cx_p = 1.1 + l1_bw / 2
        cx_c = lx + cbw / 2
        add_line(s, cx_p, l1_y + bh, cx_p, l1_y + bh + gap_v * 0.3, color=C_BLUE)
        add_line(s, cx_p, l1_y + bh + gap_v * 0.3, cx_c, l1_y + bh + gap_v * 0.3, color=C_BLUE)
        add_line(s, cx_c, l1_y + bh + gap_v * 0.3, cx_c, l2_y, color=C_BLUE)

    # ── L2 — IC filho ──
    ic_x = 5.42
    add_box(s, ic_x, l2_y, l1_bw, bh,
            'Coordenador IBI\n(Mariliana)',
            fill=C_ORANGE, fg=C_WHITE, size=10)
    cx_ic = ic_x + l1_bw / 2
    add_line(s, cx_ic, l1_y + bh, cx_ic, l2_y, color=C_ORANGE)

    # ── detalhe IC ──
    ic_items = ['Gera e popula Lista Target no HubSpot',
                'Aloca leads: funil Nacional e Regional  ⚠',
                'Define KPIs e rituais de negociação']
    for i, it in enumerate(ic_items):
        add_text(s, ic_x + 0.1, l2_y + bh + 0.05 + i * 0.28,
                 l1_bw - 0.15, 0.26,
                 '• ' + it, color=C_TEXT, size=8.5)

    # ── L2 — OPERACIONAL filhos ──
    filhos_op = [
        ('Gestão\nPromotor',  9.7),
        ('Sistemática',       11.25),
        ('Reports',           12.8),
    ]
    op_bw = 1.35
    for nome, lx in filhos_op:
        add_box(s, lx, l2_y, op_bw, bh, nome, fill=C_GREEN, size=10)
        cx_p = 9.7 + l1_bw / 2
        cx_c = lx + op_bw / 2
        add_line(s, cx_p, l1_y + bh, cx_p, l1_y + bh + gap_v * 0.3, color=C_GREEN)
        add_line(s, cx_p, l1_y + bh + gap_v * 0.3, cx_c, l1_y + bh + gap_v * 0.3, color=C_GREEN)
        add_line(s, cx_c, l1_y + bh + gap_v * 0.3, cx_c, l2_y, color=C_GREEN)

    # ── L3 — Reports sub ──
    rep_sub = ['Central Análise', 'Prest. Contas', 'Financeiro']
    rsw = 1.35
    for i, r in enumerate(rep_sub):
        lx = 12.8
        ty = l2_y + bh + 0.12 + i * 0.56
        add_box(s, lx, ty, rsw, 0.44, r,
                fill=RGBColor(0x1A, 0x8A, 0x5E), size=8.5, bold=False)
        cx_r = lx + rsw / 2
        add_line(s, lx + rsw / 2, l2_y + bh, lx + rsw / 2, ty, color=C_GREEN, width_pt=1)

    # ── Legenda ──
    legend = [('COMERCIAL', C_BLUE), ('IC', C_ORANGE), ('OPERACIONAL', C_GREEN)]
    for i, (lbl, cor) in enumerate(legend):
        add_rect(s, 0.3 + i * 1.8, 7.05, 0.25, 0.18, fill=cor, shape_type=RRECT)
        add_text(s, 0.6 + i * 1.8, 7.04, 1.5, 0.2, lbl, color=C_TEXT, size=8)
    add_box(s, 9.5, 6.95, 3.5, 0.28,
            '⚠  Papel vago — ninguém aloca leads Nacional/Regional',
            fill=C_YELLOW, fg=C_TEXT, size=9, bold=False)

def slide_3modelos(prs):
    s = blank_slide(prs)
    slide_bg(s)
    title_bar(s, '3 Modelos de Negociação com a Rede', tag='03')
    footer(s)

    headers = ['Modelo', 'Situação', 'Quem Negocia', 'HubSpot', 'Observações']
    rows = [
        ['A — Account Dedicado',    'Grandes carteiras de fornecedor',      'Gestor Nacional (dono do número)', '✅ Sim', 'Ex: JBS, BRF, Unilever'],
        ['B — Account Compartilhado','Carteiras menores / K-Account regional','K-Account Regional',              '✅ Sim', 'Atende mais de uma rede'],
        ['C — Rede Negociadora\n(Big Box)', 'Rede assume a negociação',     'Negociador da própria rede',      '❌ Não', 'Recebe pacote pré-definido'],
    ]
    add_table(s, 0.3, 0.9, 12.7, 2.8, headers, rows,
              header_fill=C_DARK, font_size=11)

    add_rect(s, 0.3, 3.85, 12.7, 0.35, fill=C_BLUE, shape_type=RRECT)
    add_text(s, 0.5, 3.88, 12.2, 0.28,
             'REGRA NACIONAL × K-ACCOUNT — o Gestor Nacional NUNCA bypassa o K-Account da conta.',
             color=C_WHITE, size=12, bold=True)

    boxes = [
        (C_BLUE,   '🎯 Gestor Nacional',
                   'Dono do número.\nResponde pelo resultado de cada grande conta.\nCoordenação com K-Account = obrigatória.'),
        (C_ORANGE, '🔑 K-Account',
                   'Sempre ponto de contato da conta.\nInformado antes de qualquer negociação.\n"Tenho oferta — vamos fechar juntos?"'),
        (C_GREEN,  '📦 Big Box',
                   'Pacote montado pela MOB ao negociador da rede.\nContém: fornecedores, o que oferecer, contato.\n❌ Ritual de retorno ainda NÃO EXISTE.'),
    ]
    bw = 4.1
    for i, (cor, titulo, corpo) in enumerate(boxes):
        l = 0.3 + i * (bw + 0.2)
        add_rect(s, l, 4.3, bw, 0.4, fill=cor, shape_type=RRECT)
        add_text(s, l + 0.1, 4.33, bw - 0.2, 0.34,
                 titulo, color=C_WHITE, size=12, bold=True)
        add_rect(s, l, 4.7, bw, 2.4,
                 fill=C_WHITE, border_color=cor, border_pt=1.5, shape_type=RRECT)
        add_text(s, l + 0.15, 4.78, bw - 0.25, 2.3,
                 corpo, color=C_TEXT, size=11)

def slide_fluxo_comercial(prs):
    s = blank_slide(prs)
    slide_bg(s)
    title_bar(s, 'Fluxo Completo — Processo Comercial', tag='03')
    footer(s)

    steps = [
        (0.45, 0.95, '[IC] Gera Lista Target',                   C_DARK,   'process'),
        (0.45, 1.78, '[IC] Popula funil HubSpot',                C_DARK,   'process'),
        (0.45, 2.61, '[IC] Qualifica: Grande Conta ou Regional?',C_ORANGE, 'decision'),
    ]

    sw, sh = 4.5, 0.65
    for l, t, txt, cor, tipo in steps:
        if tipo == 'decision':
            add_box(s, l, t, sw, sh, txt, fill=cor, size=11, shape_type=DIAM)
        else:
            add_box(s, l, t, sw, sh, txt, fill=cor, size=11, shape_type=RECT)
        if t > 0.95:
            prev_t = t - 0.83
            add_line(s, l + sw / 2, prev_t + sh,
                     l + sw / 2, t, color=C_DARK, width_pt=1.5)

    nac_l, reg_l = 0.3, 7.5
    nac_w, reg_w = 5.6, 5.5
    split_y = 2.61 + sh + 0.1

    add_line(s, 0.45 + sw / 2, 2.61 + sh, nac_l + nac_w / 2, split_y + 0.05, color=C_BLUE, width_pt=1.5)
    add_line(s, 0.45 + sw / 2, 2.61 + sh, reg_l + reg_w / 2, split_y + 0.05, color=C_GREEN, width_pt=1.5)

    add_box(s, nac_l, split_y, nac_w, 0.45,
            'NACIONAL — 80% Faturamento / 20% Quantidade', fill=C_BLUE, size=12)
    add_box(s, reg_l, split_y, reg_w, 0.45,
            'REGIONAL — 20% Faturamento / 80% Quantidade', fill=C_GREEN, size=12)

    nac_steps = [
        ('Gestor Nacional assume', C_BLUE, 3.4),
        ('Ritual semanal de relacionamento  ← A CRIAR', C_ORANGE, 4.1),
        ('Negociação (Modelo A / B / C)', C_BLUE, 4.8),
        ('Ritual mensal de fechamento  ← A CRIAR', C_ORANGE, 5.5),
        ('Lead entra em "Qualificados" HubSpot', C_DARK, 6.2),
    ]
    nsw = 5.6
    for txt, cor, t in nac_steps:
        add_box(s, nac_l, t, nsw, 0.58, txt, fill=cor, size=10, bold='A CRIAR' in txt)
        if t > 3.4:
            add_line(s, nac_l + nsw / 2, t - 0.58,
                     nac_l + nsw / 2, t, color=C_DARK)

    reg_steps = [
        ('K-Account Dedicado ou Compartilhado assume', C_GREEN, 3.4),
        ('Negociação local no HubSpot', C_GREEN, 4.1),
        ('Contas pequenas: Dash automático + book mensal', C_DARK, 4.8),
        ('KPIs de gestão do processo', C_DARK, 5.5),
    ]
    rsw = 5.5
    for txt, cor, t in reg_steps:
        add_box(s, reg_l, t, rsw, 0.58, txt, fill=cor, size=10)
        if t > 3.4:
            add_line(s, reg_l + rsw / 2, t - 0.58,
                     reg_l + rsw / 2, t, color=C_DARK)

    add_box(s, 0.3, 6.82, 12.7, 0.38,
            '⮕  PASSAGEM DE BASTÃO  →  OPERACIONAL',
            fill=C_DARK, size=13, bold=True)

def slide_sistematica(prs):
    s = blank_slide(prs)
    slide_bg(s)
    title_bar(s, 'Processo Operacional — Sistemática', tag='04')
    footer(s)

    add_rect(s, 0.3, 0.88, 12.7, 0.5, fill=C_BLUE, shape_type=RRECT)
    add_text(s, 0.5, 0.93, 12.2, 0.38,
             'Definição: mecanismo que transforma o VALOR VENDIDO em HORAS DE ATENDIMENTO para os promotores.',
             color=C_WHITE, size=13, bold=True)

    add_rect(s, 0.3, 1.5, 4.0, 2.7, fill=C_DARK, shape_type=RRECT)
    add_text(s, 0.45, 1.6, 3.7, 0.5,
             '📐 FÓRMULA CENTRAL', color=C_ORANGE, size=14, bold=True)
    add_rect(s, 0.5, 2.15, 3.6, 0.85, fill=C_BLUE, shape_type=RRECT)
    add_text(s, 0.55, 2.2, 3.5, 0.8,
             'Valor vendido ÷ R$ 45\n= Horas disponíveis',
             color=C_WHITE, size=16, bold=True, align=PP_ALIGN.CENTER)
    add_text(s, 0.5, 3.1, 3.6, 0.4,
             'Ex: R$ 9.000 ÷ 45 = 200h', color=C_YELLOW, size=13, bold=True)
    add_text(s, 0.5, 3.55, 3.6, 0.5,
             'Output → MobConnect\n(quem atende · quais lojas · quais fornecedores)',
             color=C_MGREY, size=9)

    headers_in = ['Entrada (do HubSpot)', 'Descrição']
    rows_in = [
        ['Fornecedor', 'Quem comprou — quem será atendido'],
        ['Verba',      'Quanto pagou — custo do atendimento'],
        ['Produto / Escopo', 'O que comprou — quais lojas'],
        ['Serviços extras', 'Serviços adicionais solicitados'],
    ]
    add_table(s, 4.5, 1.5, 8.5, 2.4, headers_in, rows_in,
              header_fill=C_BLUE, font_size=11)

    add_rect(s, 0.3, 4.32, 12.7, 0.38, fill=C_RED, shape_type=RRECT)
    add_text(s, 0.5, 4.35, 12.2, 0.32,
             '⚠  GAP CRÍTICO: cálculo feito em PLANILHA SEPARADA — dados existem no HubSpot mas não estão automatizados.',
             color=C_WHITE, size=12, bold=True)

    itens = [
        '• Setup inicial: parametrização completa para promotores',
        '• Intervenção diária necessária: absenteísmo, troca de fornecedor, saída de cobertura',
        '• Dois papéis distintos: Suporte (treina ferramenta) × Operacional (treina melhores práticas)',
    ]
    for i, it in enumerate(itens):
        add_text(s, 0.4, 4.88 + i * 0.38, 12.5, 0.34,
                 it, color=C_TEXT, size=11)

def slide_gestao_promotores(prs):
    s = blank_slide(prs)
    slide_bg(s)
    title_bar(s, 'Gestão de Promotores — Horas Entregues vs. Vendidas', tag='04')
    footer(s)

    add_rect(s, 0.3, 0.88, 12.7, 0.4, fill=C_BLUE, shape_type=RRECT)
    add_text(s, 0.5, 0.91, 12.2, 0.34,
             'MÉTRICA CENTRAL:  Horas Entregues (real)  vs.  Horas Vendidas (contratadas)',
             color=C_WHITE, size=14, bold=True)

    cenarios = [
        ('Cenário A', 'Entregues > Vendidas', C_RED,
         'Causa:\nDesconto excessivo na negociação\n(problema COMERCIAL)\n\nAção:\nVerificar horas ideais da lista target\nEscalar para Comercial renegociar',
         'Desconto foi ruim na negociação.\nA lista target saiu com horas ideais\nmas o fechamento foi abaixo do necessário.'),
        ('Cenário B', 'Entregues < Vendidas\n(Pontual)', C_YELLOW,
         'Causa:\nAbsenteísmo ISOLADO\ndo promotor\n\nAção:\nReposição emergencial\nHora extra',
         '❌ Monitoramento de alerta\nNÃO EXISTE — precisa ser construído.\nKPI: índice de absenteísmo pontual.'),
        ('Cenário C', 'Entregues < Vendidas\n(Recorrente)', C_RED,
         'Causa:\nProblema ESTRUTURAL\nde equipe\n\nAção:\nRevisão de equipe\nEscalação para Head RG',
         'Requer revisão completa da equipe.\nKPI: frequência de absenteísmo\nrecorrente por promotor.'),
    ]

    bw = 4.1; bh = 4.8
    for i, (titulo, subtitulo, cor, corpo, nota) in enumerate(cenarios):
        l = 0.3 + i * (bw + 0.2)
        add_rect(s, l, 1.38, bw, 0.45, fill=cor, shape_type=RRECT)
        add_text(s, l + 0.1, 1.41, bw - 0.15, 0.38,
                 titulo, color=C_WHITE, size=13, bold=True)
        add_rect(s, l, 1.83, bw, 0.52, fill=C_DARK, shape_type=RRECT)
        add_text(s, l + 0.1, 1.86, bw - 0.15, 0.46,
                 subtitulo, color=C_WHITE, size=12, bold=True, align=PP_ALIGN.CENTER)
        add_rect(s, l, 2.35, bw, 2.7,
                 fill=C_WHITE, border_color=cor, border_pt=1.5, shape_type=RRECT)
        add_text(s, l + 0.15, 2.43, bw - 0.25, 2.6,
                 corpo, color=C_TEXT, size=10.5)
        add_rect(s, l, 5.05, bw, 1.6,
                 fill=C_LGREY, border_color=C_MGREY, border_pt=1, shape_type=RRECT)
        add_text(s, l + 0.15, 5.1, bw - 0.25, 1.5,
                 nota, color=C_MGREY, size=9.5, italic=True)

def slide_central_analise(prs):
    s = blank_slide(prs)
    slide_bg(s)
    title_bar(s, 'Central de Análise — Radar / Piloto', tag='05')
    footer(s)

    add_rect(s, 0.3, 0.88, 8.6, 0.5, fill=C_DARK, shape_type=RRECT)
    add_text(s, 0.5, 0.93, 8.4, 0.4,
             'Perfil: Coordenador ANALÍTICO + ESTRATÉGICO · Lê indicadores e age · Conhece varejo',
             color=C_WHITE, size=12, bold=True)
    add_rect(s, 9.05, 0.88, 4.0, 0.5, fill=C_ORANGE, shape_type=RRECT)
    add_text(s, 9.15, 0.93, 3.8, 0.4,
             '"A máquina tem que estar pronta\npara o piloto — não o contrário."',
             color=C_WHITE, size=9.5, italic=True)

    headers4 = ['Nível', 'Objeto', 'Métricas Monitoradas']
    rows4 = [
        ['N1', 'Rede',              'Venda total · Ruptura · Absenteísmo'],
        ['N2', 'Lojas da rede',     'Performance por loja'],
        ['N3', 'Fornecedor na rede','Venda · Ruptura comercial'],
        ['N4', 'Fornecedor × Lojas','Cruzamento de efetividade'],
    ]
    add_table(s, 0.3, 1.5, 6.3, 2.5, headers4, rows4,
              header_fill=C_BLUE, font_size=11)

    freqs = [
        ('⏱ DIÁRIA',  C_RED,   'Farol vermelho\n→ Atua IMEDIATAMENTE'),
        ('📅 SEMANAL', C_ORANGE,'Revisão por projeto\n→ Ações de médio prazo'),
        ('📊 MENSAL',  C_DARK,  'Consolida resultados\n→ Prestação de contas'),
    ]
    fw = 2.9
    for i, (freq, cor, acao) in enumerate(freqs):
        l = 0.3 + i * (fw + 0.15)
        add_rect(s, l, 4.15, fw, 0.45, fill=cor, shape_type=RRECT)
        add_text(s, l + 0.1, 4.18, fw - 0.15, 0.38,
                 freq, color=C_WHITE, size=13, bold=True)
        add_rect(s, l, 4.6, fw, 0.95,
                 fill=C_WHITE, border_color=cor, border_pt=1.5, shape_type=RRECT)
        add_text(s, l + 0.12, 4.65, fw - 0.2, 0.85,
                 acao, color=C_TEXT, size=11)

    tipos_acao = [
        ('🔴 IMEDIATA',     C_RED,   'Promotor faltou\n→ Reposição no mesmo dia'),
        ('🟡 MÉDIO PRAZO',  C_YELLOW,'Fornecedor em queda\n→ Ampliar atendimento no ciclo'),
        ('🔵 ESTRUTURADA',  C_BLUE,  'Problema sistêmico\n→ Revisão completa + tendência'),
    ]
    for i, (tipo, cor, acao) in enumerate(tipos_acao):
        l = 0.3 + i * (fw + 0.15)
        add_rect(s, l, 5.65, fw, 0.38, fill=cor, shape_type=RRECT)
        add_text(s, l + 0.1, 5.67, fw - 0.15, 0.33,
                 tipo, color=C_WHITE, size=11, bold=True)
        add_rect(s, l, 6.03, fw, 0.9,
                 fill=C_WHITE, border_color=cor, border_pt=1, shape_type=RRECT)
        add_text(s, l + 0.12, 6.07, fw - 0.2, 0.82,
                 acao, color=C_TEXT, size=11)

    add_table(s, 6.7, 1.5, 6.3, 2.5,
              ['Tipo de Ação', 'Gatilho', 'Resposta'],
              [['Imediata',    'Promotor faltou',              'Reposição no mesmo dia'],
               ['Médio prazo', 'Fornecedor em queda',         'Ampliar atendimento no ciclo'],
               ['Estruturada', 'Problema sistêmico recorrente','Revisão + tendência de mudança']],
              header_fill=C_BLUE, font_size=10)

def slide_relatorios(prs):
    s = blank_slide(prs)
    slide_bg(s)
    title_bar(s, 'Prestação de Contas e Financeiro', tag='06')
    footer(s)

    add_rect(s, 0.3, 0.88, 6.2, 0.4, fill=C_BLUE, shape_type=RRECT)
    add_text(s, 0.5, 0.91, 6.0, 0.33, 'PRESTAÇÃO DE CONTAS', color=C_WHITE, size=14, bold=True)
    headers_pc = ['Destinatário', 'Formato', 'Frequência']
    rows_pc = [
        ['Rede — geral',        'Relatório geral do projeto',                    'Mensal'],
        ['Rede — por loja',     'Visão de performance por loja',                 'Mensal'],
        ['Rede — por forn.',    'Visão por fornecedor (❌ rituais a definir)',    'A definir'],
        ['Fornecedor Grande\n(80% fat.)', 'Reunião presencial + book + fotos',  'Mensal'],
        ['Fornecedor Pequeno\n(20% fat.)','Book automatizado — sem interação',   'Disparo auto'],
    ]
    add_table(s, 0.3, 1.35, 6.2, 3.4, headers_pc, rows_pc,
              header_fill=C_BLUE, font_size=10)

    add_rect(s, 6.85, 0.88, 6.2, 0.4, fill=C_DARK, shape_type=RRECT)
    add_text(s, 7.05, 0.91, 6.0, 0.33,
             'FINANCEIRO — 4 Apurações Mensais', color=C_WHITE, size=14, bold=True)
    headers_fi = ['#', 'Apuração', 'Detalhe']
    rows_fi = [
        ['1', 'Resultados',        'Venda realizada vs. contratada\n(arrecadação vs. despesas)'],
        ['2', 'Gatilhos',          'Bonificações e penalidades\ncom fornecedores'],
        ['3', 'Abatimentos NFs',   'Descontos NFs agência\n(promotor que faltou + rede)'],
        ['4', 'Carta Mensal',      'Confirma desconto + prevê gatilhos\ndo próximo período'],
    ]
    add_table(s, 6.85, 1.35, 6.2, 3.4, headers_fi, rows_fi,
              header_fill=C_DARK, font_size=10)

    add_rect(s, 0.3, 4.9, 12.7, 0.38, fill=C_ORANGE, shape_type=RRECT)
    add_text(s, 0.5, 4.93, 12.2, 0.3,
             'A Carta Mensal acompanha: evidências · fotos · book · números de performance · valor a descontar',
             color=C_WHITE, size=12, bold=True)

    add_rect(s, 0.3, 5.38, 5.9, 0.35, fill=C_RED, shape_type=RRECT)
    add_text(s, 0.5, 5.41, 5.7, 0.28,
             '❌ Rituais do Head RG com Dir. Comercial da rede: A DEFINIR por Mariliana',
             color=C_WHITE, size=10, bold=True)
    add_rect(s, 6.45, 5.38, 6.5, 0.35, fill=C_RED, shape_type=RRECT)
    add_text(s, 6.6, 5.41, 6.3, 0.28,
             '❌ Financeiro 100% manual em planilha — precisa de sistemática e rituais',
             color=C_WHITE, size=10, bold=True)

    add_text(s, 0.3, 5.85, 12.7, 1.2,
             'KPIs Financeiros a construir:\n'
             '• Taxa de cumprimento da sistemática: Horas realizadas ÷ Horas parametrizadas\n'
             '• Índice de efetividade de negociação: Leads qualificados ÷ Leads na Lista Target',
             color=C_TEXT, size=11)

def slide_papeis(prs):
    s = blank_slide(prs)
    slide_bg(s)
    title_bar(s, 'Tabela de Papéis e Responsabilidades', tag='07')
    footer(s)

    headers = ['Papel', 'Gestão', 'Execução', 'Ferramentas']
    rows = [
        ['HEAD RG 2.0',              'Gestão geral · reunião\nDiretor Comercial redes', '—', '—'],
        ['Coord. IBI (Mariliana)',    'Aloca leads Nacional/Regional', 'Gera lista target · popula HubSpot\nDefine KPIs e rituais', 'HubSpot · BI'],
        ['Gestor Nacional',          'Dono do número\ngrandes contas', 'Negociações nacionais\nCoordenação K-Account', 'HubSpot'],
        ['K-Account Dedicado',       '—', 'Negociação local\nRelacionamento Ponto Focal', 'HubSpot'],
        ['K-Account Compartilhado',  '—', 'Negociação local\nCarteiras menores', 'HubSpot'],
        ['Operacional',              'Gestão tempos real vs. contratado\nAbatimento agências · KPIs', 'Gestão promotor · Treinamento\nAjustes sistemática', 'MobConnect · Sistemática'],
        ['Central Análise (Piloto)', 'Monitora indicadores diariamente\nCorrige rota', 'Gera reports · Presta contas', '❌ Dashboard a construir'],
        ['Financeiro',               '4 apurações mensais\nEmissão NFs', 'Carta mensal\nAbatimentos e gatilhos', '⚠ Planilha manual'],
    ]
    add_table(s, 0.3, 0.88, 12.7, 6.3, headers, rows,
              header_fill=C_DARK, font_size=9.5)

def slide_ferramentas(prs):
    s = blank_slide(prs)
    slide_bg(s)
    title_bar(s, 'Ferramentas por Área', tag='07')
    footer(s)

    ferrams = [
        ('HubSpot',           C_BLUE,  '✅ Funcionando',
         'Processo Comercial · Funil Nacional e Regional\n'
         '⚠ Precisa de novas etapas (rituais)\n'
         '⚠ Separação Nacional vs Regional a fazer'),
        ('BI Comercial',      C_ORANGE,'⚠ Parcial',
         'Inteligência Comercial\n'
         '⚠ BI existe mas não alimenta\ndashboards adequadamente\n'
         '"Deveria estar na cara do piloto"'),
        ('Sistemática RG',    C_YELLOW,'⚠ Manual',
         'Processo Operacional\n'
         '❌ Parametrização manual hoje\n'
         '❌ Cálculo de horas em planilha\nSeparada do HubSpot'),
        ('MobConnect',        C_GREEN, '✅ Existe',
         'Operacional — Promotores\n'
         'Plataforma de atividades\npara os promotores em campo'),
        ('MobControl',        C_GREEN, '✅ Existe',
         'Operacional — Campo\n'
         'Captura dados em campo\nIntegração rede ↔ MOB'),
        ('Dashboard (Piloto)',C_RED,   '❌ Não existe',
         'Gestão / Análise\n'
         '❌ PRÉ-REQUISITO para contratar o Piloto\n'
         '"A máquina tem que estar pronta"'),
    ]

    bw = 4.1; bh = 3.3
    for i, (nome, cor, status, desc) in enumerate(ferrams):
        col = i % 3
        row = i // 3
        l = 0.3 + col * (bw + 0.2)
        t = 0.9 + row * (bh + 0.1)
        add_rect(s, l, t, bw, 0.45, fill=cor, shape_type=RRECT)
        add_text(s, l + 0.12, t + 0.05, bw - 0.7, 0.35,
                 nome, color=C_WHITE, size=13, bold=True)
        status_color = C_GREEN if '✅' in status else (C_RED if '❌' in status else C_YELLOW)
        add_box(s, l + bw - 1.4, t + 0.05, 1.3, 0.35,
                status, fill=status_color, fg=C_WHITE, size=9, bold=True)
        add_rect(s, l, t + 0.45, bw, bh - 0.45,
                 fill=C_WHITE, border_color=cor, border_pt=1.5, shape_type=RRECT)
        add_text(s, l + 0.15, t + 0.52, bw - 0.25, bh - 0.6,
                 desc, color=C_TEXT, size=10.5)

def slide_gargalos(prs):
    s = blank_slide(prs)
    slide_bg(s)
    title_bar(s, 'Gargalos Críticos Identificados', tag='08')
    footer(s)

    gargalos = [
        ('1', 'Sistemática não automatizada',
              'Distribuição de horas para promotores feita MANUALMENTE\nDados estão no HubSpot — cálculo não foi integrado',
              C_RED, '🔴 ALTA'),
        ('2', 'Dashboard de indicadores INEXISTENTE',
              'Piloto sem "máquina pronta" — não consegue atuar, só observar\nPré-requisito para contratar o Coordenador de Análise',
              C_RED, '🔴 ALTA'),
        ('3', 'Rituais da rede fora do HubSpot',
              'Sem rastreabilidade — fica só na cabeça do Closer\nNão é possível controlar nem medir relacionamento com redes',
              C_RED, '🔴 ALTA'),
        ('4', 'Coordenador IBI sem papel definido',
              'Ninguém aloca leads entre funil Nacional e Regional\nRegra de ouro sem executor: lista target sem destino claro',
              C_RED, '🔴 ALTA'),
        ('5', 'Ritual Big Box inexistente',
              'Processo de fechamento no Modelo C sem rastreabilidade\nK-Account não tem onde registrar retorno do negociador da rede',
              C_RED, '🔴 ALTA'),
        ('6', 'BI RG não alimenta dashboards operacionais',
              '"O BI que foi criado para o RG deveria ser essa coisa na cara"\nVisão existe mas não está acessível ao time',
              C_YELLOW, '🟡 MÉDIA'),
        ('7', 'Processos não documentados por etapa',
              'Estrutura modelada para pessoas — quebra quando a pessoa sai\n"Escrevemos o processo primeiro, depois buscamos quem se encaixa"',
              C_RED, '🔴 ALTA'),
        ('8', 'Sistemática operacional profunda em aberto',
              'Como automatizar, quem intervém e quando — nova sessão necessária\nTravou na reunião — bloco marcado com Marcelo',
              C_YELLOW, '🟡 EM ABERTO'),
    ]

    bw, bh = 6.1, 0.7; gap = 0.12
    top_start = 0.88
    for i, (num, titulo, desc, cor, prioridade) in enumerate(gargalos):
        col = i % 2
        row = i // 2
        l = 0.3 + col * (bw + 0.2)
        t = top_start + row * (bh + gap)
        add_rect(s, l, t, 0.5, bh, fill=cor, shape_type=RRECT)
        add_text(s, l + 0.06, t + 0.15, 0.4, 0.45,
                 num, color=C_WHITE, size=18, bold=True, align=PP_ALIGN.CENTER)
        add_rect(s, l + 0.5, t, bw - 0.5, bh,
                 fill=C_WHITE, border_color=cor, border_pt=1, shape_type=RRECT)
        add_text(s, l + 0.65, t + 0.04, bw - 1.6, 0.3,
                 titulo, color=C_TEXT, size=10.5, bold=True)
        add_box(s, l + bw - 1.0, t + 0.04, 0.9, 0.28,
                prioridade.split()[0], fill=cor, fg=C_WHITE, size=8, bold=True)
        add_text(s, l + 0.65, t + 0.35, bw - 0.75, 0.32,
                 desc.split('\n')[0], color=C_MGREY, size=9)

def slide_acoes(prs):
    s = blank_slide(prs)
    slide_bg(s)
    title_bar(s, 'Próximas Ações — Prioridades Imediatas', tag='09')
    footer(s)

    acoes = [
        ('1', 'Definir rituais\nGestor Nacional e K-Accounts', 'Mariliana (IC)',     '🔴 ALTA',
               'Ritual semanal de relacionamento + ritual mensal de fechamento\nEntrar como etapa no funil HubSpot'),
        ('2', 'Criar etapas de rituais\nno funil HubSpot',     'Mariliana + equipe','🔴 ALTA',
               'Para o Head RG controlar e rastrear todas as negociações\nSeparar funil Nacional e funil Regional'),
        ('3', 'Definir ritual de retorno\ndo negociador Big Box','Mariliana (IC)',   '🔴 ALTA',
               'Como o K-Account registra o retorno no HubSpot\nRastreabilidade do Modelo C de negociação'),
        ('4', 'Definir KPIs de sucesso\npor rede (Nacional/Regional)','Mariliana (IC)','🔴 ALTA',
               'KPIs separados por funil\nBase para gestão e prestação de contas'),
        ('5', 'Automatizar cálculo\nda sistemática no HubSpot', 'Operações',        '🟡 MÉDIA',
               'Eliminar planilha separada\nDados já existem no HubSpot — falta integração'),
        ('6', 'Construir dashboard\nde indicadores (Piloto)',   'IC / BI',           '🟡 MÉDIA',
               'Pré-requisito ANTES de contratar o Coordenador de Análise\n"A máquina tem que estar pronta para o piloto"'),
        ('7', 'Destrinchar sistemática\noperacional profunda',  'Marcelo + equipe', '🔴 EM ABERTO',
               'Como automatizar, quem intervém e quando\nNova sessão marcada — ficou travado na reunião'),
    ]

    bw, bh = 5.9, 0.88; gap_h = 0.15; gap_c = 0.3
    for i, (num, titulo, resp, urg, desc) in enumerate(acoes):
        col = i % 2
        row = i // 2
        l = 0.25 + col * (bw + gap_c)
        t = 0.88 + row * (bh + gap_h)
        cor = C_RED if '🔴' in urg else C_YELLOW
        add_rect(s, l, t, 0.52, bh, fill=cor, shape_type=RRECT)
        add_text(s, l + 0.06, t + 0.22, 0.42, 0.44,
                 num, color=C_WHITE, size=20, bold=True, align=PP_ALIGN.CENTER)
        add_rect(s, l + 0.52, t, bw - 0.52, bh,
                 fill=C_WHITE, border_color=cor, border_pt=1, shape_type=RRECT)
        add_text(s, l + 0.65, t + 0.04, bw - 1.65, 0.44,
                 titulo, color=C_TEXT, size=10, bold=True)
        add_box(s, l + bw - 1.08, t + 0.04, 1.0, 0.28,
                resp, fill=C_DARK, fg=C_WHITE, size=7.5, bold=False)
        add_text(s, l + 0.65, t + 0.5, bw - 0.75, 0.35,
                 desc.split('\n')[0], color=C_MGREY, size=8.5)

def slide_kpis(prs):
    s = blank_slide(prs)
    slide_bg(s)
    title_bar(s, 'KPIs e Métricas de Sucesso', tag='10')
    footer(s)

    headers = ['KPI', 'Fórmula / Lógica', 'Freq.', 'Dono']
    rows = [
        ['Horas vendidas vs. entregues', 'Horas contratadas − Horas realizadas\npor rede', 'Semanal', 'Operacional'],
        ['Índice de absenteísmo',        'Faltas isoladas vs. recorrentes\npor promotor', 'Diário', 'Operacional'],
        ['Ruptura operacional',          'Lojas sem atendimento ÷\nLojas contratadas', 'Semanal', 'Central Análise'],
        ['Venda em unidades / forn.',    'Unidades vendidas × loja\npor fornecedor', 'Mensal', 'Central Análise'],
        ['Taxa de cumprimento sistemática','Horas realizadas ÷\nHoras parametrizadas', 'Semanal', 'Operacional'],
        ['Efetividade de negociação',    'Leads qualificados ÷\nLeads na Lista Target', 'Mensal', 'IC'],
    ]
    add_table(s, 0.3, 0.88, 12.7, 4.2, headers, rows,
              header_fill=C_DARK, font_size=11)

    add_rect(s, 0.3, 5.22, 12.7, 0.45, fill=C_BLUE, shape_type=RRECT)
    add_text(s, 0.5, 5.27, 12.2, 0.35,
             'REPORT SEMANAL — Head RG × Operações',
             color=C_WHITE, size=14, bold=True)

    rep_items = [
        '• Quais redes estão ABAIXO do nível de atendimento contratado',
        '• O que foi feito — ações tomadas',
        '• Houve mudanças na sistemática?',
        '• Promotores com absenteísmo RECORRENTE — plano de ação',
    ]
    for i, it in enumerate(rep_items):
        add_text(s, 0.5, 5.78 + i * 0.34, 12.2, 0.3,
                 it, color=C_TEXT, size=11)

def slide_equacao(prs):
    s = blank_slide(prs)
    add_rect(s, 0, 0, 13.333, 7.5, fill=C_DARK, shape_type=RRECT)
    add_rect(s, 0, 0, 0.4, 7.5, fill=C_ORANGE, shape_type=RRECT)
    add_rect(s, 0, 7.1, 13.333, 0.4, fill=C_ORANGE, shape_type=RRECT)

    add_text(s, 1.0, 0.5, 12, 0.55, 'RG 2.0 — Equação do Sucesso', color=C_MGREY, size=16)
    add_text(s, 1.0, 1.1, 12, 1.0,
             '✅  SUCESSO', color=C_GREEN, size=48, bold=True)
    add_text(s, 1.0, 2.0, 12, 0.7,
             'Mais venda em unidades  +  Menor ruptura operacional',
             color=C_WHITE, size=22, bold=True)

    add_rect(s, 1.0, 2.9, 5.6, 1.8,
             fill=RGBColor(0x14, 0x29, 0x52), shape_type=RRECT)
    add_text(s, 1.15, 3.0, 5.3, 0.38, '❌  DEFLATORS', color=C_RED, size=16, bold=True)
    for i, it in enumerate(['Absenteísmo de promotor', 'Ruptura comercial']):
        add_text(s, 1.15, 3.45 + i * 0.45, 5.3, 0.38,
                 '• ' + it, color=C_WHITE, size=14)

    add_rect(s, 7.0, 2.9, 5.9, 1.8,
             fill=RGBColor(0x14, 0x29, 0x52), shape_type=RRECT)
    add_text(s, 7.15, 3.0, 5.6, 0.38,
             '🎯  PRIORIDADE IMEDIATA', color=C_ORANGE, size=16, bold=True)
    for i, it in enumerate(['Rituais comerciais no HubSpot',
                            'Dashboard Piloto construído']):
        add_text(s, 7.15, 3.45 + i * 0.45, 5.6, 0.38,
                 '• ' + it, color=C_WHITE, size=14)

    add_text(s, 1.0, 5.0, 11, 0.5,
             '"O processo não é pessoa — escrevemos o processo primeiro."',
             color=C_MGREY, size=16, italic=True)
    add_text(s, 1.0, 5.6, 6, 0.4,
             'Mob2Con  |  RG 2.0  |  26/05/2026', color=C_MGREY, size=13)
    add_box(s, 7.5, 5.5, 5.5, 0.55,
            'Próxima sessão: Sistemática Operacional Profunda',
            fill=C_ORANGE, fg=C_WHITE, size=13, bold=True)

# ── GERAR ──────────────────────────────────────────────────────────────────────

def gerar(output='RG20_Apresentacao_Mob2Con.pptx'):
    prs = new_prs()

    print('[1/18]  Capa...')
    slide_capa(prs)
    print('[2/18]  Agenda...')
    slide_agenda(prs)
    print('[3/18]  Diagnóstico e Filosofia...')
    slide_diagnostico(prs)
    print('[4/18]  Organograma...')
    slide_organograma(prs)
    print('[5/18]  3 Modelos de Negociação...')
    slide_3modelos(prs)
    print('[6/18]  Fluxo Comercial...')
    slide_fluxo_comercial(prs)
    print('[7/18]  Sistemática Operacional...')
    slide_sistematica(prs)
    print('[8/18]  Gestão de Promotores...')
    slide_gestao_promotores(prs)
    print('[9/18]  Central de Análise...')
    slide_central_analise(prs)
    print('[10/18] Prestação de Contas e Financeiro...')
    slide_relatorios(prs)
    print('[11/18] Tabela de Papéis...')
    slide_papeis(prs)
    print('[12/18] Ferramentas por Área...')
    slide_ferramentas(prs)
    print('[13/18] Gargalos Críticos...')
    slide_gargalos(prs)
    print('[14/18] Próximas Ações...')
    slide_acoes(prs)
    print('[15/18] KPIs e Métricas...')
    slide_kpis(prs)
    print('[16/18] Equação do Sucesso...')
    slide_equacao(prs)

    prs.save(output)
    print(f'\n[OK] Apresentação gerada: {output}')
    print(f'     {len(prs.slides)} slides  |  16:9 widescreen  |  paleta Mob2Con')

if __name__ == '__main__':
    import os
    os.chdir(r'g:\Outros computadores\Meu computador\Controle Base\Projetos, Robos e Automação\Projetos Git\Projetos Extras (Portfolio)\OCR\mari2')
    gerar('RG20_Apresentacao_Mob2Con.pptx')
