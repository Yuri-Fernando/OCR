"""
Gerador de apresentação PowerPoint — Processo RG2
Mob2Con | Reunião 26/05/2026
Design fiel ao Mapeamento As-Is original: paleta laranja/roxo, cards pastéis, barra gradiente.
"""

import sys, subprocess, os

try:
    from pptx import Presentation
except ImportError:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "python-pptx"])
    from pptx import Presentation

from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN

# ─── Paleta Mob2Con ───────────────────────────────────────────────────────────
LARANJA      = RGBColor(0xE8, 0x72, 0x28)
ROXO         = RGBColor(0x6B, 0x3A, 0x9A)
ROXO_MEDIO   = RGBColor(0x8B, 0x50, 0xB0)
AZUL         = RGBColor(0x3A, 0x5A, 0xB8)
CINZA_ESCURO = RGBColor(0x1A, 0x1A, 0x2E)
CINZA_MEDIO  = RGBColor(0x66, 0x66, 0x66)
CINZA_CLARO  = RGBColor(0xF2, 0xF2, 0xF2)
BRANCO       = RGBColor(0xFF, 0xFF, 0xFF)
VERDE        = RGBColor(0x27, 0xAE, 0x60)
VERMELHO     = RGBColor(0xE7, 0x3C, 0x3E)

# Gradiente de fases (laranja → roxo → azul, como no original)
COR_FASE = [
    RGBColor(0xE8, 0x72, 0x28),
    RGBColor(0xC8, 0x60, 0x70),
    RGBColor(0x9B, 0x48, 0x90),
    RGBColor(0x6B, 0x3A, 0x9A),
    RGBColor(0x3A, 0x5A, 0xB8),
]

# Pastéis para cards
LAVANDA     = RGBColor(0xED, 0xE8, 0xF8)
PESSEGO     = RGBColor(0xFE, 0xF0, 0xE0)
HORTELA     = RGBColor(0xE8, 0xF8, 0xF0)
AZUL_PASTEL = RGBColor(0xE8, 0xF0, 0xFE)
ROSA_PASTEL = RGBColor(0xF8, 0xE8, 0xEA)

LARGURA = Inches(13.33)
ALTURA  = Inches(7.5)
TOTAL   = 12


# ─── Helpers ──────────────────────────────────────────────────────────────────

def nova_apresentacao():
    prs = Presentation()
    prs.slide_width  = LARGURA
    prs.slide_height = ALTURA
    return prs

def slide_em_branco(prs):
    return prs.slides.add_slide(prs.slide_layouts[6])

def fundo(slide, cor):
    bg = slide.background
    bg.fill.solid()
    bg.fill.fore_color.rgb = cor

def rect(slide, x, y, w, h, cor):
    s = slide.shapes.add_shape(1, x, y, w, h)
    s.line.fill.background()
    s.fill.solid()
    s.fill.fore_color.rgb = cor
    return s

def txt(slide, texto, x, y, w, h, tam=14, cor=CINZA_ESCURO,
        bold=False, italic=False, align=PP_ALIGN.LEFT, wrap=True):
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = wrap
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = texto
    r.font.size      = Pt(tam)
    r.font.color.rgb = cor
    r.font.bold      = bold
    r.font.italic    = italic
    p.alignment      = align
    return tb

def num(slide, n):
    txt(slide, f"{n}/{TOTAL}",
        Inches(12.5), Inches(7.18), Inches(0.72), Inches(0.22),
        tam=9, cor=CINZA_MEDIO, align=PP_ALIGN.RIGHT)

def logo_m(slide):
    rect(slide, Inches(12.65), Inches(0.09), Inches(0.52), Inches(0.52), ROXO)
    txt(slide, "M", Inches(12.67), Inches(0.10), Inches(0.48), Inches(0.46),
        tam=20, cor=BRANCO, bold=True, align=PP_ALIGN.CENTER)

def barra(slide):
    """Barra fina laranja|roxo no topo — simula gradiente do original"""
    rect(slide, 0, 0, Inches(8.0), Inches(0.09), LARANJA)
    rect(slide, Inches(8.0), 0, Inches(5.33), Inches(0.09), ROXO)

def header(slide, titulo, sub=""):
    barra(slide)
    logo_m(slide)
    if sub:
        txt(slide, sub, Inches(0.5), Inches(0.14), Inches(11.8), Inches(0.22),
            tam=9, cor=CINZA_MEDIO)
    txt(slide, titulo, Inches(0.5), Inches(0.36), Inches(11.8), Inches(0.55),
        tam=22, cor=CINZA_ESCURO, bold=True)

def card(slide, x, y, w, h, cor_bg, titulo, cor_titulo, corpo, tam=12):
    """Card pastel: fundo suave, titulo colorido em negrito, corpo cinza"""
    rect(slide, x, y, w, h, cor_bg)
    txt(slide, titulo, x + Inches(0.22), y + Inches(0.22),
        w - Inches(0.4), Inches(0.55),
        tam=16, cor=cor_titulo, bold=True, wrap=True)
    txt(slide, corpo, x + Inches(0.22), y + Inches(0.88),
        w - Inches(0.4), h - Inches(1.02),
        tam=tam, cor=CINZA_MEDIO, wrap=True)

def rodape(slide, texto):
    rect(slide, Inches(0.5), Inches(6.88), Inches(12.33), Inches(0.38), PESSEGO)
    txt(slide, texto, Inches(0.72), Inches(6.94), Inches(11.9), Inches(0.28),
        tam=10, cor=LARANJA, italic=True, align=PP_ALIGN.CENTER)


# ─── Slides ───────────────────────────────────────────────────────────────────

def slide_capa(prs):
    s = slide_em_branco(prs)
    fundo(s, BRANCO)

    # Painel esquerdo laranja
    rect(s, 0, 0, Inches(5.9), ALTURA, LARANJA)
    # Sobreposição roxa no canto direito do painel (profundidade)
    rect(s, Inches(4.0), 0, Inches(1.9), ALTURA, ROXO_MEDIO)
    # Elementos geométricos decorativos (quadrados como no original)
    rect(s, Inches(0.6), Inches(0.5), Inches(0.8), Inches(0.8), ROXO)
    rect(s, Inches(1.8), Inches(1.0), Inches(0.6), Inches(0.6), ROXO_MEDIO)
    rect(s, Inches(3.0), Inches(5.5), Inches(1.0), Inches(1.0), ROXO)
    rect(s, Inches(1.2), Inches(5.8), Inches(0.5), Inches(0.5), ROXO_MEDIO)

    # Logo/marca no painel
    txt(s, "MOB2CON", Inches(0.45), Inches(3.0), Inches(3.5), Inches(0.65),
        tam=26, cor=BRANCO, bold=True)
    txt(s, "Inteligência que vira sell-out.",
        Inches(0.45), Inches(3.7), Inches(4.5), Inches(0.38),
        tam=12, cor=BRANCO, italic=True)

    # Divisória vertical
    rect(s, Inches(5.9), 0, Emu(60), ALTURA, RGBColor(0xDD, 0xDD, 0xDD))

    # Título direito
    txt(s, "Mapeamento de\nProcesso",
        Inches(6.4), Inches(1.8), Inches(6.5), Inches(2.1),
        tam=40, cor=CINZA_ESCURO, bold=True)

    rect(s, Inches(6.4), Inches(4.0), Inches(4.8), Inches(0.07), LARANJA)

    txt(s, "RG2 — Estrutura Comercial e Operacional",
        Inches(6.4), Inches(4.15), Inches(6.5), Inches(0.52),
        tam=18, cor=ROXO, bold=True)

    txt(s, "Reunião: 26/05/2026   |   Participantes: Marcelo, Mari e equipe",
        Inches(6.4), Inches(5.15), Inches(6.5), Inches(0.38),
        tam=12, cor=CINZA_MEDIO)

    txt(s, "Gerado via transcrição Whisper + OCR do mapeamento As-Is original",
        Inches(6.4), Inches(7.0), Inches(6.5), Inches(0.35),
        tam=9, cor=CINZA_MEDIO, italic=True)
    return s


def slide_contexto(prs):
    s = slide_em_branco(prs)
    fundo(s, BRANCO)
    header(s, "Contexto e Filosofia da Reunião")
    num(s, 2)

    card(s, Inches(0.5), Inches(1.12), Inches(3.9), Inches(5.48),
         LAVANDA, "Foco: RG2", ROXO,
         "Discussao exclusiva sobre o RG2.\n\nRG1 ja avancou bem — sera tratado em sessao separada.\n\nPartida do zero para estruturar processos adequados para cada etapa do produto.")

    card(s, Inches(4.72), Inches(1.12), Inches(3.9), Inches(5.48),
         PESSEGO, "O diagnostico", LARANJA,
         "\"A gente nao evoluiu. Em processos, nem em ferramentas, e muito menos em gente para fazer as atividades.\"\n\nGatilho: cliente de ~R$30k sem atendimento adequado reforcou urgencia de estruturar Grandes Contas.")

    card(s, Inches(8.93), Inches(1.12), Inches(3.9), Inches(5.48),
         HORTELA, "Processo nao e pessoa", VERDE,
         "Principio fundante:\n\n\"Toda vez que se modela o processo para as pessoas, o processo quebra.\"\n\nEstrutura primeiro. Depois busca-se quem se encaixa. Nunca o contrario.")

    rodape(s, "Reuniao 26/05/2026 | Marcelo, Mari e equipe | Objetivo: definir estrutura de processos antes de definir responsaveis")
    return s


def slide_topologia(prs):
    s = slide_em_branco(prs)
    fundo(s, BRANCO)
    header(s, "Topologia Comercial RG2", "Visao macro da estrutura proposta — 4 areas interdependentes")
    num(s, 3)

    # Bloco RG2 central no topo
    rect(s, Inches(5.42), Inches(1.12), Inches(2.5), Inches(0.55), CINZA_ESCURO)
    txt(s, "RG2", Inches(5.44), Inches(1.15), Inches(2.46), Inches(0.5),
        tam=18, cor=BRANCO, bold=True, align=PP_ALIGN.CENTER)

    # Linha horizontal conectora
    rect(s, Inches(0.5), Inches(2.15), Inches(12.33), Emu(28), CINZA_MEDIO)

    pilares = [
        (Inches(0.5),  LAVANDA, ROXO,   "COMERCIAL",
         "Nacional / Grandes Contas\n(80% do faturamento)\n\nAccount Dedicado\nexemplo: WBS, BRF\n\nAccount Compartilhado\ncarteiras menores"),
        (Inches(3.62), PESSEGO, LARANJA, "INTELIGENCIA\nCOMERCIAL",
         "Coordenador IBI\naloca leads entre\nNacional e Regional\n\nPAPEL NAO DEFINIDO\nhoje — gargalo critico"),
        (Inches(6.74), HORTELA, VERDE,   "OPERACIONAL",
         "Gestao de Agencia\ne Promotores\n\nSistematica RG\nconversao venda\nem horas de atendimento"),
        (Inches(9.86), AZUL_PASTEL, AZUL, "FINANCEIRO\n& REPORT",
         "Apuracao mensal\nde resultados e gatilhos\n\nPrestacao de contas\npara rede e fornecedores"),
    ]

    for x, bg, cor, titulo, corpo in pilares:
        w = Inches(3.0)
        # Linha vertical descendo do conector ate o bloco
        rect(s, x + Inches(1.42), Inches(2.15), Emu(28), Inches(0.3), CINZA_MEDIO)
        rect(s, x, Inches(2.45), w, Inches(4.6), bg)
        txt(s, titulo, x + Inches(0.15), Inches(2.62), w - Inches(0.3), Inches(0.58),
            tam=13, cor=cor, bold=True, wrap=True, align=PP_ALIGN.CENTER)
        rect(s, x + Inches(0.15), Inches(3.28), w - Inches(0.3), Emu(24), cor)
        txt(s, corpo, x + Inches(0.15), Inches(3.42), w - Inches(0.3), Inches(3.45),
            tam=11, cor=CINZA_MEDIO, wrap=True)

    rodape(s, "Ferramenta central: HubSpot  |  BI para dashboards  |  Sistematica operacional ainda nao existe")
    return s


def slide_comercial_nacional(prs):
    s = slide_em_branco(prs)
    fundo(s, BRANCO)
    header(s, "Processo Comercial — Nacional / Grandes Contas",
           "Regra 80/20: gestor dedicado para as contas que representam 80% do faturamento")
    num(s, 4)

    # 5 fases no topo
    fases = [
        ("1\nIdentificacao", "Qualificar como\nGrande Conta"),
        ("2\nAlocacao",      "Nacional ou\nRegional?"),
        ("3\nRituais",       "Semanal +\nMensal fechamento"),
        ("4\nNegociacao",    "Fornecedor +\nRede (ou Big Box)"),
        ("5\nBastao",        "Comercial passa\npara Operacional"),
    ]
    for i, (nome, desc) in enumerate(fases):
        x = Inches(0.5 + i * 2.45)
        rect(s, x, Inches(1.12), Inches(2.3), Inches(0.85), COR_FASE[i])
        txt(s, f"FASE {nome}", x + Inches(0.1), Inches(1.15),
            Inches(2.12), Inches(0.52), tam=11, cor=BRANCO, bold=True, wrap=True, align=PP_ALIGN.CENTER)
        if i < 4:
            txt(s, "›", x + Inches(2.32), Inches(1.38),
                Inches(0.18), Inches(0.35), tam=20, cor=CINZA_MEDIO, bold=True, align=PP_ALIGN.CENTER)

    # 3 swim lanes simplificadas
    lanes = [
        (Inches(2.08), Inches(1.25), LAVANDA, ROXO,
         "Inteligencia\nComercial",
         [("Gera lista target\n(base ABRAS)\nFonte: HubSpot", Inches(0.5)),
          ("Identifica e qualifica\ngrande conta\nno HubSpot", Inches(2.95))]),
        (Inches(3.48), Inches(1.2), PESSEGO, LARANJA,
         "Coordenador\nIBI",
         [("Distribui lead:\nfunil Nacional\nou Regional", Inches(2.95))]),
        (Inches(4.78), Inches(1.52), HORTELA, VERDE,
         "Gestor Nacional\n+ K-Count",
         [("Ritual semanal\nde relacionamento\ncom cliente", Inches(5.4)),
          ("Ritual mensal\nde fechamento\nno HubSpot", Inches(8.1)),
          ("Negocia com\nfornecedor e/ou\nrede", Inches(10.6))]),
    ]

    for y, h, bg, cor, label, passos in lanes:
        rect(s, Inches(0.08), y, Inches(0.88), h, bg)
        txt(s, label, Inches(0.1), y + Inches(0.12),
            Inches(0.84), h - Inches(0.24),
            tam=9, cor=cor, bold=True, wrap=True, align=PP_ALIGN.CENTER)
        for desc, x_p in passos:
            rect(s, x_p, y + Inches(0.1), Inches(2.25), h - Inches(0.2), CINZA_CLARO)
            rect(s, x_p, y + Inches(0.1), Emu(28), h - Inches(0.2), cor)
            txt(s, desc, x_p + Inches(0.12), y + Inches(0.2),
                Inches(2.05), h - Inches(0.4),
                tam=10, cor=CINZA_ESCURO, wrap=True)

    # Nota pequenas contas
    rect(s, Inches(0.5), Inches(6.56), Inches(12.33), Inches(0.32), PESSEGO)
    txt(s, "Pequenas contas (regionais):", Inches(0.7), Inches(6.60),
        Inches(3.2), Inches(0.25), tam=10, cor=LARANJA, bold=True)
    txt(s, "Sem ritual de reuniao — recebem dash automatizado + book de evidencias mensal (disparo automatico, sem interacao humana recorrente)",
        Inches(3.95), Inches(6.60), Inches(8.8), Inches(0.25),
        tam=10, cor=CINZA_MEDIO)
    return s


def slide_modelos_negociacao(prs):
    s = slide_em_branco(prs)
    fundo(s, BRANCO)
    header(s, "Modelos de Negociacao com a Rede",
           "Tres modelos — cada um com regras de acesso e coordenacao distintas")
    num(s, 5)

    modelos = [
        (LAVANDA, ROXO,
         "Account\nDedicado",
         "Para grandes carteiras de fornecedores.\nExemplo: WBS, BRF, Colgate.",
         "Gestor Nacional\nnegociador",
         "HubSpot: SIM", ROXO),
        (PESSEGO, LARANJA,
         "Account\nCompartilhado",
         "Carteiras menores, divididas entre varios projetos e clientes.",
         "K-Count regional\nnegociador",
         "HubSpot: SIM", LARANJA),
        (HORTELA, VERDE,
         "Rede Negociadora\n(Big Box)",
         "A rede assume a negociacao diretamente.\nSem licenca HubSpot — custo impraticavel.",
         "Negociador da rede\n(sem vinculo Mob2Con)",
         "HubSpot: NAO\nRecebe pacote Big Box", VERDE),
    ]

    for i, (bg, cor, nome, desc, resp, acesso, cor_ac) in enumerate(modelos):
        x = Inches(0.5 + i * 4.12)
        w = Inches(3.85)
        rect(s, x, Inches(1.12), w, Inches(5.45), bg)
        txt(s, nome, x + Inches(0.2), Inches(1.32), w - Inches(0.38), Inches(0.72),
            tam=20, cor=cor, bold=True, wrap=True)
        rect(s, x + Inches(0.2), Inches(2.12), w - Inches(0.38), Emu(22), cor)
        txt(s, desc, x + Inches(0.2), Inches(2.25), w - Inches(0.38), Inches(1.2),
            tam=12, cor=CINZA_MEDIO, wrap=True)
        txt(s, "Responsavel:", x + Inches(0.2), Inches(3.55),
            w - Inches(0.38), Inches(0.28), tam=10, cor=CINZA_ESCURO, bold=True)
        txt(s, resp, x + Inches(0.2), Inches(3.85), w - Inches(0.38), Inches(0.52),
            tam=13, cor=cor, bold=True, wrap=True)
        rect(s, x + Inches(0.2), Inches(4.55), w - Inches(0.38), Inches(0.52), cor_ac)
        txt(s, acesso, x + Inches(0.3), Inches(4.61), w - Inches(0.55), Inches(0.4),
            tam=11, cor=BRANCO, bold=True, wrap=True)

    # Regra de coordenacao
    rect(s, Inches(0.5), Inches(6.72), Inches(12.33), Inches(0.55), AZUL_PASTEL)
    txt(s, "Regra Nacional x K-Count:",
        Inches(0.72), Inches(6.77), Inches(4.0), Inches(0.26),
        tam=10, cor=ROXO, bold=True)
    txt(s, "Quando fornecedor nacional aparece em conta do K-Count regional, o Gestor Nacional COORDENA com o K-Count — nunca bypassa. K-Count e sempre o ponto de contato da conta, independente de quem negocia.",
        Inches(4.85), Inches(6.77), Inches(8.0), Inches(0.46),
        tam=10, cor=CINZA_MEDIO, wrap=True)
    return s


def slide_sistematica(prs):
    s = slide_em_branco(prs)
    fundo(s, BRANCO)
    header(s, "Processo Operacional — Sistematica",
           "Converter valor de venda em horas de atendimento parametrizadas para promotores")
    num(s, 6)

    # Formula central
    rect(s, Inches(0.5), Inches(1.12), Inches(12.33), Inches(1.1), CINZA_ESCURO)
    txt(s, "Formula central:", Inches(0.72), Inches(1.22), Inches(2.8), Inches(0.35),
        tam=12, cor=PESSEGO)
    txt(s, "Valor vendido  /  45  =  Horas de atendimento disponiveis",
        Inches(3.4), Inches(1.22), Inches(9.2), Inches(0.62),
        tam=22, cor=BRANCO, bold=True, align=PP_ALIGN.CENTER)
    txt(s, "Exemplo: R$ 9.000 / 45 = 200 horas de atendimento",
        Inches(0.72), Inches(1.85), Inches(11.9), Inches(0.28),
        tam=12, cor=CINZA_MEDIO, italic=True, align=PP_ALIGN.CENTER)

    # Entradas
    txt(s, "ENTRADAS — vem do HubSpot", Inches(0.5), Inches(2.35),
        Inches(5.5), Inches(0.32), tam=12, cor=ROXO, bold=True)

    entradas = [
        ("Quem comprou", "Fornecedor",    LAVANDA,    ROXO),
        ("Quanto pagou", "Verba",         PESSEGO,    LARANJA),
        ("O que comprou","Prod / Escopo", HORTELA,    VERDE),
        ("Lojas",        "atendidas",     AZUL_PASTEL, AZUL),
    ]
    for i, (label, sub, bg, cor) in enumerate(entradas):
        x = Inches(0.5 + i * 1.42)
        rect(s, x, Inches(2.75), Inches(1.32), Inches(1.45), bg)
        rect(s, x, Inches(2.75), Inches(1.32), Inches(0.08), cor)
        txt(s, label, x + Inches(0.1), Inches(2.9), Inches(1.15), Inches(0.5),
            tam=11, cor=CINZA_ESCURO, bold=True, wrap=True)
        txt(s, sub, x + Inches(0.1), Inches(3.48), Inches(1.15), Inches(0.38),
            tam=10, cor=cor, wrap=True)

    txt(s, "->", Inches(6.28), Inches(3.15), Inches(0.55), Inches(0.55),
        tam=24, cor=CINZA_MEDIO, bold=True, align=PP_ALIGN.CENTER)

    # Saida
    txt(s, "SAIDA", Inches(6.95), Inches(2.35), Inches(5.8), Inches(0.32),
        tam=12, cor=VERDE, bold=True)
    rect(s, Inches(6.95), Inches(2.75), Inches(6.0), Inches(1.45), HORTELA)
    rect(s, Inches(6.95), Inches(2.75), Emu(28), Inches(1.45), VERDE)
    txt(s, "Atividades parametrizadas para promotores:",
        Inches(7.15), Inches(2.92), Inches(5.65), Inches(0.45),
        tam=13, cor=CINZA_ESCURO, bold=True, wrap=True)
    txt(s, "Quem atende  |  Quais lojas  |  Quais fornecedores",
        Inches(7.15), Inches(3.45), Inches(5.65), Inches(0.6),
        tam=12, cor=CINZA_MEDIO, wrap=True)

    # GAP critico
    rect(s, Inches(0.5), Inches(4.42), Inches(12.33), Inches(1.72), ROSA_PASTEL)
    rect(s, Inches(0.5), Inches(4.42), Inches(0.1), Inches(1.72), VERMELHO)
    txt(s, "GAP CRITICO", Inches(0.72), Inches(4.52),
        Inches(3.5), Inches(0.35), tam=13, cor=VERMELHO, bold=True)
    txt(s, "Essa sistematica NAO EXISTE hoje.",
        Inches(0.72), Inches(4.93), Inches(12.0), Inches(0.3),
        tam=13, cor=CINZA_ESCURO, bold=True)
    txt(s, "Os acordos comerciais saem do HubSpot mas nao alimentam automaticamente a distribuicao de horas para os promotores. Parametrizacao e 100% manual. A sistematica muda TODOS OS DIAS: absenteismo de promotor, troca de fornecedor, cobertura emergencial de loja.",
        Inches(0.72), Inches(5.28), Inches(12.0), Inches(0.75),
        tam=11, cor=CINZA_MEDIO, wrap=True)
    return s


def slide_gestao_promotores(prs):
    s = slide_em_branco(prs)
    fundo(s, BRANCO)
    header(s, "Processo Operacional — Gestao de Promotores",
           "Monitoramento continuo: Horas entregues vs. Horas vendidas")
    num(s, 7)

    txt(s, "Cenarios de desvio e acao", Inches(0.5), Inches(1.12),
        Inches(7.0), Inches(0.32), tam=13, cor=ROXO, bold=True)

    cenarios = [
        (ROSA_PASTEL, VERMELHO,
         "Entregues > Vendidas",
         "Desconto excessivo na negociacao comercial",
         "Escalar para Comercial renegociar contrato"),
        (PESSEGO, LARANJA,
         "Entregues < Vendidas\n(pontual)",
         "Absenteismo isolado de promotor",
         "Repor emergencialmente hoje — hora extra ou cobertura"),
        (LAVANDA, ROXO,
         "Entregues < Vendidas\n(recorrente)",
         "Problema estrutural da equipe",
         "Revisao de equipe + escalacao para Marcelo na reuniao semanal"),
    ]

    for i, (bg, cor, titulo, causa, acao) in enumerate(cenarios):
        x = Inches(0.5 + i * 4.1)
        rect(s, x, Inches(1.52), Inches(3.85), Inches(2.85), bg)
        rect(s, x, Inches(1.52), Inches(3.85), Inches(0.09), cor)
        txt(s, titulo, x + Inches(0.18), Inches(1.70), Inches(3.52), Inches(0.52),
            tam=13, cor=cor, bold=True, wrap=True)
        txt(s, "Causa: " + causa, x + Inches(0.18), Inches(2.28),
            Inches(3.52), Inches(0.55), tam=11, cor=CINZA_MEDIO, wrap=True)
        txt(s, "Acao: " + acao, x + Inches(0.18), Inches(2.90),
            Inches(3.52), Inches(0.42), tam=11, cor=CINZA_ESCURO, bold=True, wrap=True)

    txt(s, "4 niveis de monitoramento do projeto", Inches(0.5), Inches(4.58),
        Inches(7.0), Inches(0.32), tam=13, cor=ROXO, bold=True)

    niveis = [
        ("N1 — Rede",            "Venda total, ruptura, absenteismo",              LAVANDA,    ROXO),
        ("N2 — Lojas da rede",   "Performance por loja individual",                PESSEGO,    LARANJA),
        ("N3 — Fornecedor/Rede", "Venda e ruptura comercial do fornecedor na rede",HORTELA,    VERDE),
        ("N4 — Forn. x Lojas",   "Cruzamento de efetividade por loja",             AZUL_PASTEL, AZUL),
    ]
    for i, (nivel, metrica, bg, cor) in enumerate(niveis):
        col = i % 2
        row = i // 2
        x = Inches(0.5 + col * 6.22)
        y = Inches(5.05 + row * 0.75)
        rect(s, x, y, Inches(5.95), Inches(0.65), bg)
        txt(s, nivel, x + Inches(0.18), y + Inches(0.12),
            Inches(2.35), Inches(0.42), tam=11, cor=cor, bold=True)
        txt(s, metrica, x + Inches(2.6), y + Inches(0.12),
            Inches(3.15), Inches(0.42), tam=11, cor=CINZA_MEDIO)

    rodape(s, "Sucesso: Mais venda + Menor ruptura  |  Deflators: Absenteismo de promotor + Ruptura comercial")
    return s


def slide_radar(prs):
    s = slide_em_branco(prs)
    fundo(s, BRANCO)
    header(s, "Central de Analise — Radar / Piloto",
           "Coordenador analitico e estrategico que le indicadores e age sobre eles")
    num(s, 8)

    freq = [
        (ROSA_PASTEL, VERMELHO, "DIARIO",
         "Monitora indices criticos.\nFarol vermelho = atua imediatamente.\nNao planeja para amanha — resolve agora."),
        (PESSEGO, LARANJA, "SEMANAL",
         "Revisao de cada projeto ativo.\nAcoes de medio prazo.\nReuniao com operacoes para cobrar resultados."),
        (LAVANDA, ROXO, "MENSAL\n(Fechamento)",
         "Consolida todos os resultados.\nGera books de performance.\nPrestacao de contas para rede e fornecedores."),
    ]

    for i, (bg, cor, freq_txt, desc) in enumerate(freq):
        x = Inches(0.5 + i * 4.1)
        w = Inches(3.85)
        rect(s, x, Inches(1.12), w, Inches(2.72), bg)
        txt(s, freq_txt, x + Inches(0.22), Inches(1.32), w - Inches(0.42), Inches(0.62),
            tam=22, cor=cor, bold=True)
        rect(s, x + Inches(0.22), Inches(2.02), w - Inches(0.42), Emu(22), cor)
        txt(s, desc, x + Inches(0.22), Inches(2.15), w - Inches(0.42), Inches(1.55),
            tam=12, cor=CINZA_MEDIO, wrap=True)

    txt(s, "Tipos de acao por urgencia", Inches(0.5), Inches(4.0),
        Inches(7.0), Inches(0.32), tam=13, cor=ROXO, bold=True)

    acoes = [
        (VERMELHO, "Imediata",     "Promotor faltou -> repor hoje. Nao espera reuniao."),
        (LARANJA,  "Medio prazo",  "Fornecedor em queda -> ampliar atendimento no proximo ciclo."),
        (ROXO,     "Estruturada",  "Problema sistemico -> tendencia de mudanca + revisao de processo."),
    ]
    for i, (cor, tipo, desc) in enumerate(acoes):
        y = Inches(4.48 + i * 0.72)
        rect(s, Inches(0.5), y, Inches(0.1), Inches(0.6), cor)
        rect(s, Inches(0.6), y, Inches(12.23), Inches(0.6), CINZA_CLARO)
        txt(s, tipo, Inches(0.8), y + Inches(0.1),
            Inches(2.2), Inches(0.42), tam=12, cor=cor, bold=True)
        txt(s, desc, Inches(3.1), y + Inches(0.1),
            Inches(9.55), Inches(0.42), tam=12, cor=CINZA_MEDIO)

    rect(s, Inches(0.5), Inches(6.68), Inches(12.33), Inches(0.58), PESSEGO)
    txt(s, "Perfil necessario:", Inches(0.72), Inches(6.77),
        Inches(2.3), Inches(0.28), tam=10, cor=LARANJA, bold=True)
    txt(s, "Analitico + Estrategico + Conhecimento de varejo.  \"A maquina de indicadores tem que estar pronta para o piloto. Se ele tiver que fazer a sintonia do motor, nao da.\"",
        Inches(3.1), Inches(6.77), Inches(9.55), Inches(0.42),
        tam=10, cor=CINZA_MEDIO, italic=True, wrap=True)
    return s


def slide_prestacao(prs):
    s = slide_em_branco(prs)
    fundo(s, BRANCO)
    header(s, "Prestacao de Contas e Financeiro",
           "Ciclo mensal de reports, books e apuracoes")
    num(s, 9)

    areas = [
        (LAVANDA, ROXO, "Prestacao de\nContas para a Rede",
         ["Relatorio geral do projeto",
          "Performance por loja",
          "Por fornecedor (desagregado)"]),
        (PESSEGO, LARANJA, "Book de Performance\npara Fornecedores",
         ["Grandes (80%): reuniao presencial\n+ book com evidencias",
          "Pequenos (20%): book automatizado\n+ disparo mensal (sem reuniao)"]),
        (HORTELA, VERDE, "Apuracoes Financeiras\nMensais — 4 tipos",
         ["Resultados: venda realizada vs. contratada",
          "Gatilhos: bonificacoes e penalidades",
          "Abatimentos nas NFs de agencia",
          "Carta mensal: confirma valor + preve\ngatilhos do proximo periodo"]),
    ]

    for i, (bg, cor, titulo, itens) in enumerate(areas):
        x = Inches(0.5 + i * 4.12)
        w = Inches(3.85)
        rect(s, x, Inches(1.12), w, Inches(5.65), bg)
        txt(s, titulo, x + Inches(0.22), Inches(1.32), w - Inches(0.42), Inches(0.72),
            tam=15, cor=cor, bold=True, wrap=True)
        rect(s, x + Inches(0.22), Inches(2.12), w - Inches(0.42), Emu(22), cor)
        for j, item in enumerate(itens):
            y = Inches(2.28 + j * 1.12)
            rect(s, x + Inches(0.22), y, Emu(28), Inches(0.95), cor)
            txt(s, item, x + Inches(0.42), y + Inches(0.05),
                w - Inches(0.68), Inches(0.98), tam=11, cor=CINZA_MEDIO, wrap=True)
    return s


def slide_ferramentas(prs):
    s = slide_em_branco(prs)
    fundo(s, BRANCO)
    header(s, "Ferramentas por Area",
           "Mapeamento atual das ferramentas e lacunas identificadas")
    num(s, 10)

    rect(s, Inches(0.5), Inches(1.12), Inches(12.33), Inches(0.48), CINZA_ESCURO)
    colunas = [
        ("AREA",         Inches(0.5),  Inches(2.7)),
        ("FERRAMENTA",   Inches(3.3),  Inches(2.8)),
        ("STATUS",       Inches(6.2),  Inches(1.5)),
        ("SITUACAO ATUAL", Inches(7.8), Inches(4.9)),
    ]
    for col, x, w in colunas:
        txt(s, col, x + Inches(0.12), Inches(1.18), w - Inches(0.2), Inches(0.38),
            tam=11, cor=BRANCO, bold=True)

    linhas = [
        ("Comercial",               "HubSpot",              "OK",      VERDE,
         "Funcionando. Precisa de novas etapas para rituais de negociacao."),
        ("Inteligencia Comercial",  "BI + HubSpot",         "ATENCAO", LARANJA,
         "BI existe mas nao alimenta dashboards operacionais adequadamente."),
        ("Operacional",             "Sistematica RG",       "ATENCAO", LARANJA,
         "Parametrizacao manual. Precisa de automacao para distribuicao de horas."),
        ("Gestao / Radar",          "Dashboard indicadores","CRITICO",  VERMELHO,
         "Nao existe. Precisa ser construido do zero — pre-requisito para o Piloto."),
        ("Financeiro",              "Manual / planilha",    "ATENCAO", LARANJA,
         "Sem ferramenta dedicada. Apuracoes manuais mensais."),
    ]

    for j, (area, ferr, status, cor_s, sit) in enumerate(linhas):
        y = Inches(1.6 + j * 0.9)
        bg = CINZA_CLARO if j % 2 == 0 else BRANCO
        rect(s, Inches(0.5), y, Inches(12.33), Inches(0.84), bg)
        txt(s, area, Inches(0.62), y + Inches(0.12), Inches(2.55), Inches(0.62),
            tam=12, cor=CINZA_ESCURO, bold=True, wrap=True)
        txt(s, ferr, Inches(3.42), y + Inches(0.12), Inches(2.65), Inches(0.62),
            tam=12, cor=ROXO_MEDIO, wrap=True)
        rect(s, Inches(6.32), y + Inches(0.2), Inches(1.3), Inches(0.44), cor_s)
        txt(s, status, Inches(6.36), y + Inches(0.25), Inches(1.22), Inches(0.34),
            tam=10, cor=BRANCO, bold=True, align=PP_ALIGN.CENTER)
        txt(s, sit, Inches(7.92), y + Inches(0.12), Inches(4.72), Inches(0.62),
            tam=10, cor=CINZA_MEDIO, wrap=True)
    return s


def slide_gargalos(prs):
    s = slide_em_branco(prs)
    fundo(s, BRANCO)
    header(s, "Principais Gargalos do Processo Atual")
    num(s, 11)

    # 3 + 2 layout (identico ao slide de Gargalos do mapeamento original)
    gargalos = [
        (LAVANDA, ROXO, "1. Processo nao e pessoa",
         "Estrutura sendo modelada para as pessoas disponiveis, nao para o processo ideal. Quando a pessoa sai, o processo quebra."),
        (PESSEGO, LARANJA, "2. Sistematica nao automatizada",
         "Distribuicao de horas para promotores feita manualmente todo dia. Acordos saem do HubSpot mas nao alimentam a sistematica."),
        (HORTELA, VERDE, "3. Rituais da rede fora do HubSpot",
         "Rituais de negociacao ficam apenas na agenda e cabeca do Closer. Sem rastreabilidade, sem SLA."),
        (AZUL_PASTEL, AZUL, "4. Papel do Coordenador IBI indefinido",
         "Ninguem aloca leads entre funis Nacional e Regional. Hoje Marcelo absorve essa funcao — nao escala."),
        (ROSA_PASTEL, VERMELHO, "5. Dashboard de indicadores inexistente",
         "O Piloto nao tem maquina pronta. BI do RG existe mas nao entrega visao operacional. Precisa ser construido do zero."),
    ]

    w = Inches(3.9)
    h = Inches(2.45)

    for i in range(3):
        bg, cor, titulo, corpo = gargalos[i]
        x = Inches(0.5 + i * 4.15)
        rect(s, x, Inches(1.12), w, h, bg)
        txt(s, titulo, x + Inches(0.22), Inches(1.32), w - Inches(0.42), Inches(0.52),
            tam=14, cor=cor, bold=True, wrap=True)
        txt(s, corpo, x + Inches(0.22), Inches(1.92), w - Inches(0.42), h - Inches(0.88),
            tam=11, cor=CINZA_MEDIO, wrap=True)

    for i in range(2):
        bg, cor, titulo, corpo = gargalos[3 + i]
        x = Inches(2.27 + i * 4.82)
        y = Inches(3.75)
        rect(s, x, y, w, h, bg)
        txt(s, titulo, x + Inches(0.22), y + Inches(0.22), w - Inches(0.42), Inches(0.52),
            tam=14, cor=cor, bold=True, wrap=True)
        txt(s, corpo, x + Inches(0.22), y + Inches(0.82), w - Inches(0.42), h - Inches(0.88),
            tam=11, cor=CINZA_MEDIO, wrap=True)

    rodape(s, "\"A gente nao evoluiu. Em processos, nem em ferramentas, e muito menos em gente para fazer as atividades.\" — Marcelo")
    return s


def slide_proximas_acoes(prs):
    s = slide_em_branco(prs)
    fundo(s, BRANCO)
    header(s, "Proximas Acoes e Decisoes",
           "Saidas diretas da reuniao — itens com responsavel e contexto definidos")
    num(s, 12)

    acoes = [
        (COR_FASE[0], "Criar etapa de rituais\nno HubSpot",
         "Mari + equipe", "Para nao ficar so na agenda e cabeca do Closer."),
        (COR_FASE[1], "Definir funil Nacional\nvs. Regional no HubSpot",
         "Coord. Comercial (IBI)", "Separar os 80% (grandes contas) dos regionais."),
        (COR_FASE[2], "Construir sistematica\nvenda -> horas",
         "Operacoes", "Parametrizar calculo automatico no HubSpot."),
        (COR_FASE[3], "Construir dashboard\nde indicadores",
         "IC / BI", "Pre-requisito para contratar o Piloto/Radar."),
        (COR_FASE[4], "Definir perfil do\nCoordenador — Piloto",
         "Marcelo", "Analitico + estrategico + experiencia em varejo."),
        (ROXO_MEDIO,  "Ajustar BI do RG\npara visao operacional",
         "TI / BI", "BI existe mas nao entrega visao operacional na cara."),
        (CINZA_MEDIO, "Retomar sistematica\noperacional — nova sessao",
         "Marcelo + equipe", "Travou aqui. Necessaria sessao dedicada para destravar."),
    ]

    for i, (cor, acao, resp, ctx) in enumerate(acoes):
        col = i % 4
        row = i // 4
        x = Inches(0.4 + col * 3.12)
        y = Inches(1.12 + row * 3.0)
        w = Inches(2.92)
        h = Inches(2.72)
        rect(s, x, y, w, Inches(0.42), cor)
        txt(s, f"0{i+1}", x + Inches(0.1), y + Inches(0.07),
            Inches(0.38), Inches(0.3), tam=14, cor=BRANCO, bold=True)
        txt(s, acao, x + Inches(0.5), y + Inches(0.05),
            w - Inches(0.58), Inches(0.36), tam=10, cor=BRANCO, bold=True, wrap=True)
        rect(s, x, y + Inches(0.42), w, h - Inches(0.42), CINZA_CLARO)
        txt(s, "Responsavel:", x + Inches(0.12), y + Inches(0.52),
            w - Inches(0.2), Inches(0.25), tam=9, cor=CINZA_MEDIO)
        txt(s, resp, x + Inches(0.12), y + Inches(0.78),
            w - Inches(0.2), Inches(0.42), tam=11, cor=cor, bold=True, wrap=True)
        txt(s, ctx, x + Inches(0.12), y + Inches(1.28),
            w - Inches(0.2), Inches(1.25), tam=10, cor=CINZA_MEDIO, wrap=True)
    return s


# ─── Montagem ─────────────────────────────────────────────────────────────────

def gerar(caminho_saida):
    print("[->] Gerando apresentacao RG2 com design Mob2Con...")
    prs = nova_apresentacao()

    slide_capa(prs);               print("  [ok] 1/12 - Capa")
    slide_contexto(prs);           print("  [ok] 2/12 - Contexto e Filosofia")
    slide_topologia(prs);          print("  [ok] 3/12 - Topologia RG2")
    slide_comercial_nacional(prs); print("  [ok] 4/12 - Comercial Nacional")
    slide_modelos_negociacao(prs); print("  [ok] 5/12 - Modelos de Negociacao")
    slide_sistematica(prs);        print("  [ok] 6/12 - Sistematica Operacional")
    slide_gestao_promotores(prs);  print("  [ok] 7/12 - Gestao de Promotores")
    slide_radar(prs);              print("  [ok] 8/12 - Central de Analise (Radar)")
    slide_prestacao(prs);          print("  [ok] 9/12 - Prestacao de Contas")
    slide_ferramentas(prs);        print("  [ok] 10/12 - Ferramentas")
    slide_gargalos(prs);           print("  [ok] 11/12 - Gargalos")
    slide_proximas_acoes(prs);     print("  [ok] 12/12 - Proximas Acoes")

    prs.save(caminho_saida)
    print(f"\n[ok] Salvo em: {caminho_saida}")
    print("     12 slides | Paleta Mob2Con laranja/roxo | Cards pasteis")


if __name__ == "__main__":
    base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    saida = os.path.join(base, "processo_rg2.pptx")
    gerar(saida)
