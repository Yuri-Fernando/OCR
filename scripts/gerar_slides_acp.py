"""
Gerador de apresentação PowerPoint - Entrevista ACP (Abordagem Centrada na Pessoa)
Design minimalista para trabalho acadêmico
"""

from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt
import copy

# ─── Paleta de cores ──────────────────────────────────────────────────────────
AZUL_ESCURO   = RGBColor(0x2B, 0x4C, 0x6F)   # #2B4C6F – fundo de destaque
AZUL_MEDIO    = RGBColor(0x3D, 0x6E, 0x9E)   # #3D6E9E – elementos secundários
AZUL_CLARO    = RGBColor(0xD6, 0xE8, 0xF5)   # #D6E8F5 – fundo suave
BRANCO        = RGBColor(0xFF, 0xFF, 0xFF)
CINZA_ESCURO  = RGBColor(0x33, 0x33, 0x33)   # #333333 – texto principal
CINZA_MEDIO   = RGBColor(0x77, 0x77, 0x77)   # #777777 – texto secundário
CINZA_CLARO   = RGBColor(0xF5, 0xF5, 0xF5)   # #F5F5F5 – fundo alternativo
VERDE_SUAVE   = RGBColor(0x4C, 0x9B, 0x9B)   # #4C9B9B – acento temático

LARGURA  = Inches(13.33)
ALTURA   = Inches(7.5)


# ─── Helpers ─────────────────────────────────────────────────────────────────

def nova_apresentacao():
    prs = Presentation()
    prs.slide_width  = LARGURA
    prs.slide_height = ALTURA
    return prs


def slide_em_branco(prs):
    layout = prs.slide_layouts[6]   # totalmente em branco
    return prs.slides.add_slide(layout)


def fundo(slide, cor: RGBColor):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = cor


def rect(slide, x, y, w, h, cor_fill: RGBColor, transparente=False):
    shape = slide.shapes.add_shape(
        1,  # MSO_SHAPE_TYPE.RECTANGLE
        x, y, w, h
    )
    shape.line.fill.background()   # sem borda
    if transparente:
        shape.fill.background()
    else:
        shape.fill.solid()
        shape.fill.fore_color.rgb = cor_fill
    return shape


def caixa_texto(slide, texto, x, y, w, h,
                tamanho=20, cor=CINZA_ESCURO, negrito=False,
                italico=False, alinhamento=PP_ALIGN.LEFT, wrap=True):
    txBox = slide.shapes.add_textbox(x, y, w, h)
    tf = txBox.text_frame
    tf.word_wrap = wrap
    p = tf.paragraphs[0]
    run = p.add_run()
    run.text = texto
    run.font.size  = Pt(tamanho)
    run.font.color.rgb = cor
    run.font.bold  = negrito
    run.font.italic = italico
    p.alignment = alinhamento
    return txBox


def linha_divisoria(slide, y, cor=AZUL_MEDIO, espessura=Pt(1)):
    line = slide.shapes.add_shape(
        1,
        Inches(0.6), y, Inches(12.13), Emu(2)
    )
    line.fill.solid()
    line.fill.fore_color.rgb = cor
    line.line.fill.background()
    return line


def numero_slide(slide, num, total, cor=CINZA_MEDIO):
    caixa_texto(slide, f"{num} / {total}",
                Inches(12.0), Inches(7.1),
                Inches(1.0), Inches(0.3),
                tamanho=9, cor=cor, alinhamento=PP_ALIGN.RIGHT)


# ─── Layouts de slide ─────────────────────────────────────────────────────────

def slide_capa(prs):
    s = slide_em_branco(prs)
    fundo(s, BRANCO)

    # Barra lateral esquerda
    rect(s, Inches(0), Inches(0), Inches(0.5), ALTURA, AZUL_ESCURO)

    # Linha horizontal decorativa
    rect(s, Inches(0.8), Inches(3.3), Inches(5.8), Emu(3), AZUL_MEDIO)

    # Informações da instituição (editáveis)
    caixa_texto(s, "[NOME DA FACULDADE / UNIVERSIDADE]",
                Inches(0.9), Inches(0.45),
                Inches(11.5), Inches(0.5),
                tamanho=11, cor=CINZA_MEDIO, italico=True)

    caixa_texto(s, "[CURSO]   •   [DISCIPLINA]   •   [ANO/SEMESTRE]",
                Inches(0.9), Inches(0.95),
                Inches(11.5), Inches(0.4),
                tamanho=10, cor=CINZA_MEDIO)

    # Título principal
    caixa_texto(s, "Abordagem Centrada na Pessoa",
                Inches(0.9), Inches(1.6),
                Inches(9.5), Inches(0.9),
                tamanho=36, cor=AZUL_ESCURO, negrito=True)

    caixa_texto(s, "Entrevista com Profissional da Psicologia Humanista",
                Inches(0.9), Inches(2.5),
                Inches(9.5), Inches(0.7),
                tamanho=20, cor=AZUL_MEDIO)

    # Separador
    rect(s, Inches(0.9), Inches(3.4), Inches(5.5), Emu(2), AZUL_CLARO)

    # Campos editáveis
    caixa_texto(s, "Integrantes:",
                Inches(0.9), Inches(3.7),
                Inches(5.5), Inches(0.35),
                tamanho=11, cor=CINZA_MEDIO, negrito=True)

    campos = [
        "[Nome do Integrante 1]",
        "[Nome do Integrante 2]",
        "[Nome do Integrante 3]",
        "[Nome do Integrante 4]",
        "[Nome do Integrante 5]",
    ]
    for i, campo in enumerate(campos):
        caixa_texto(s, campo,
                    Inches(0.9), Inches(4.05 + i * 0.38),
                    Inches(5.5), Inches(0.36),
                    tamanho=11, cor=CINZA_ESCURO)

    caixa_texto(s, "Professor(a): [Nome do Professor]",
                Inches(0.9), Inches(6.15),
                Inches(5.5), Inches(0.35),
                tamanho=11, cor=CINZA_ESCURO)

    # Imagem de fundo decorativa (canto direito)
    rect(s, Inches(8.5), Inches(2.2), Inches(4.5), Inches(4.8), AZUL_CLARO)

    caixa_texto(s, "Carl Rogers\n(1902 – 1987)\nFundador da ACP",
                Inches(9.0), Inches(5.5),
                Inches(3.5), Inches(1.3),
                tamanho=10, cor=AZUL_ESCURO, italico=True, alinhamento=PP_ALIGN.CENTER)

    # Nota sobre a imagem
    caixa_texto(s, "[inserir foto do entrevistado ou imagem temática]",
                Inches(8.7), Inches(2.4),
                Inches(4.0), Inches(3.0),
                tamanho=10, cor=CINZA_MEDIO, italico=True, alinhamento=PP_ALIGN.CENTER)

    return s


def slide_agenda(prs, total):
    s = slide_em_branco(prs)
    fundo(s, BRANCO)

    rect(s, Inches(0), Inches(0), LARGURA, Inches(1.4), AZUL_ESCURO)
    caixa_texto(s, "Agenda", Inches(0.7), Inches(0.4),
                Inches(11.0), Inches(0.7),
                tamanho=28, cor=BRANCO, negrito=True)

    itens = [
        ("01", "Introdução à ACP"),
        ("02", "Sobre o Entrevistado"),
        ("03", "Por que escolher a ACP?"),
        ("04", "O que é a ACP – em palavras simples"),
        ("05", "Demandas mais frequentes"),
        ("06", "Empatia no processo terapêutico"),
        ("07", "Aceitação Incondicional Positiva"),
        ("08", "Autenticidade e congruência"),
        ("09", "Diretividade na ACP"),
        ("10", "Sofrimento intenso – ansiedade, depressão e luto"),
        ("11", "Maior desafio clínico"),
        ("12", "Contato genuíno consigo mesmo"),
        ("13", "Caso clínico marcante"),
        ("14", "Desconexão emocional e identidade"),
        ("15", "ACP na sociedade contemporânea"),
        ("16", "Aprendizados com os pacientes"),
        ("17", "Conselhos para estudantes de psicologia"),
        ("18", "Leituras recomendadas"),
        ("19", "O que mais encanta na ACP"),
        ("20", "Conclusão"),
    ]

    col1 = itens[:10]
    col2 = itens[10:]

    for i, (num, texto) in enumerate(col1):
        y = Inches(1.65 + i * 0.52)
        rect(s, Inches(0.6), y + Inches(0.04),
             Inches(0.38), Inches(0.38), AZUL_CLARO)
        caixa_texto(s, num, Inches(0.63), y + Inches(0.03),
                    Inches(0.36), Inches(0.4),
                    tamanho=10, cor=AZUL_ESCURO, negrito=True, alinhamento=PP_ALIGN.CENTER)
        caixa_texto(s, texto, Inches(1.1), y,
                    Inches(5.6), Inches(0.5),
                    tamanho=11, cor=CINZA_ESCURO)

    for i, (num, texto) in enumerate(col2):
        y = Inches(1.65 + i * 0.52)
        rect(s, Inches(7.0), y + Inches(0.04),
             Inches(0.38), Inches(0.38), AZUL_CLARO)
        caixa_texto(s, num, Inches(7.03), y + Inches(0.03),
                    Inches(0.36), Inches(0.4),
                    tamanho=10, cor=AZUL_ESCURO, negrito=True, alinhamento=PP_ALIGN.CENTER)
        caixa_texto(s, texto, Inches(7.5), y,
                    Inches(5.6), Inches(0.5),
                    tamanho=11, cor=CINZA_ESCURO)

    numero_slide(s, 2, total)
    return s


def slide_introducao(prs, total):
    s = slide_em_branco(prs)
    fundo(s, BRANCO)

    rect(s, Inches(0), Inches(0), LARGURA, Inches(1.4), AZUL_ESCURO)
    caixa_texto(s, "Introdução à ACP", Inches(0.7), Inches(0.4),
                Inches(11.0), Inches(0.7),
                tamanho=28, cor=BRANCO, negrito=True)

    caixa_texto(s, "Abordagem Centrada na Pessoa (ACP)",
                Inches(0.7), Inches(1.7),
                Inches(11.5), Inches(0.6),
                tamanho=18, cor=AZUL_ESCURO, negrito=True)

    intro = (
        "A Abordagem Centrada na Pessoa (ACP) foi desenvolvida pelo psicólogo norte-americano "
        "Carl Rogers (1902–1987), tornando-se um dos pilares da Psicologia Humanista. "
        "Rogers partiu da crença de que todo ser humano possui uma tendência natural ao crescimento "
        "e à autorrealização — a chamada tendência atualizante."
    )
    caixa_texto(s, intro,
                Inches(0.7), Inches(2.35),
                Inches(11.5), Inches(1.2),
                tamanho=13, cor=CINZA_ESCURO)

    caixa_texto(s, "As três condições facilitadoras (atitudes básicas):",
                Inches(0.7), Inches(3.7),
                Inches(11.5), Inches(0.5),
                tamanho=14, cor=AZUL_ESCURO, negrito=True)

    condicoes = [
        ("Empatia",
         "Capacidade de compreender o mundo interno do outro, "
         "como se fosse o próprio — sem perder o 'como se'."),
        ("Aceitação Incondicional Positiva",
         "Acolhimento do cliente sem julgamentos, valorizando "
         "a pessoa independentemente de seus comportamentos."),
        ("Congruência / Autenticidade",
         "Presença genuína do terapeuta: transparência, sem "
         "fachada ou fingimento na relação terapêutica."),
    ]

    cores_condicoes = [AZUL_ESCURO, VERDE_SUAVE, AZUL_MEDIO]

    for i, (titulo, descr) in enumerate(condicoes):
        x = Inches(0.6 + i * 4.23)
        y = Inches(4.25)
        rect(s, x, y, Inches(3.9), Inches(2.7), AZUL_CLARO)
        rect(s, x, y, Inches(3.9), Inches(0.42), cores_condicoes[i])
        caixa_texto(s, titulo, x + Inches(0.12), y + Inches(0.07),
                    Inches(3.7), Inches(0.35),
                    tamanho=12, cor=BRANCO, negrito=True)
        caixa_texto(s, descr, x + Inches(0.12), y + Inches(0.5),
                    Inches(3.7), Inches(2.1),
                    tamanho=11, cor=CINZA_ESCURO)

    numero_slide(s, 3, total)
    return s


def slide_entrevistado(prs, total):
    s = slide_em_branco(prs)
    fundo(s, BRANCO)

    rect(s, Inches(0), Inches(0), LARGURA, Inches(1.4), AZUL_ESCURO)
    caixa_texto(s, "Sobre o Entrevistado", Inches(0.7), Inches(0.4),
                Inches(11.0), Inches(0.7),
                tamanho=28, cor=BRANCO, negrito=True)

    # Espaço para foto
    rect(s, Inches(0.7), Inches(1.7), Inches(3.2), Inches(4.5), AZUL_CLARO)
    caixa_texto(s, "[Foto do\nEntrevistado]",
                Inches(0.7), Inches(3.4),
                Inches(3.2), Inches(1.0),
                tamanho=12, cor=CINZA_MEDIO, italico=True, alinhamento=PP_ALIGN.CENTER)

    campos = [
        ("Nome",          "[Nome completo do profissional]"),
        ("Formação",      "[Instituição de graduação e ano]"),
        ("Especialização","[Especialização / Pós-graduação]"),
        ("CRP",           "[Número do CRP]"),
        ("Área de Atuação", "Psicologia Clínica — Abordagem Centrada na Pessoa"),
        ("Local",         "[Cidade / Clínica / Consultório]"),
        ("Experiência",   "[Tempo de atuação na ACP]"),
    ]

    for i, (label, valor) in enumerate(campos):
        y = Inches(1.7 + i * 0.72)
        caixa_texto(s, label + ":", Inches(4.2), y,
                    Inches(2.0), Inches(0.38),
                    tamanho=11, cor=AZUL_ESCURO, negrito=True)
        caixa_texto(s, valor, Inches(6.3), y,
                    Inches(6.5), Inches(0.38),
                    tamanho=11, cor=CINZA_ESCURO)
        if i < len(campos) - 1:
            rect(s, Inches(4.2), y + Inches(0.58), Inches(8.7), Emu(1), AZUL_CLARO)

    numero_slide(s, 4, total)
    return s


def slide_pergunta(prs, numero_slide_val, total,
                   numero_q, pergunta, resposta,
                   cor_topo=None, nota=None):
    if cor_topo is None:
        cor_topo = AZUL_ESCURO

    s = slide_em_branco(prs)
    fundo(s, BRANCO)

    # Topo colorido
    rect(s, Inches(0), Inches(0), LARGURA, Inches(1.4), cor_topo)

    # Badge com número da pergunta
    rect(s, Inches(0.5), Inches(0.35), Inches(0.65), Inches(0.65), BRANCO)
    caixa_texto(s, str(numero_q), Inches(0.51), Inches(0.35),
                Inches(0.63), Inches(0.65),
                tamanho=18, cor=cor_topo, negrito=True, alinhamento=PP_ALIGN.CENTER)

    caixa_texto(s, pergunta, Inches(1.3), Inches(0.35),
                Inches(11.5), Inches(0.7),
                tamanho=18, cor=BRANCO, negrito=True)

    # Ícone de aspas
    caixa_texto(s, "“", Inches(0.5), Inches(1.45),
                Inches(0.7), Inches(1.0),
                tamanho=60, cor=AZUL_CLARO)

    caixa_texto(s, resposta,
                Inches(1.2), Inches(1.55),
                Inches(11.5), Inches(5.2),
                tamanho=14, cor=CINZA_ESCURO)

    # Linha decorativa lateral
    rect(s, Inches(0), Inches(1.4), Inches(0.12), Inches(6.1), cor_topo)

    if nota:
        caixa_texto(s, f"* {nota}",
                    Inches(0.7), Inches(6.9),
                    Inches(11.5), Inches(0.35),
                    tamanho=9, cor=CINZA_MEDIO, italico=True)

    numero_slide(s, numero_slide_val, total)
    return s


def slide_conclusao(prs, total):
    s = slide_em_branco(prs)
    fundo(s, BRANCO)

    rect(s, Inches(0), Inches(0), LARGURA, Inches(1.4), AZUL_ESCURO)
    caixa_texto(s, "Conclusão", Inches(0.7), Inches(0.4),
                Inches(11.0), Inches(0.7),
                tamanho=28, cor=BRANCO, negrito=True)

    pontos = [
        ("A escuta como instrumento de cura",
         "Na ACP, a relação terapêutica é o elemento central. Ouvir com presença genuína já "
         "constitui, por si só, um ato terapêutico poderoso."),
        ("O ser humano como potência",
         "A abordagem sustenta a crença de que cada pessoa carrega em si os recursos para "
         "crescer e resolver suas próprias questões — o papel do terapeuta é acompanhar esse processo."),
        ("Relevância contemporânea",
         "Em uma sociedade marcada pela aceleração e pela padronização, a ACP reafirma o "
         "cuidado individualizado e o respeito à singularidade de cada ser."),
        ("Formação contínua",
         "O entrevistado destacou a importância do processo pessoal, da supervisão e do "
         "contato permanente com a comunidade acadêmica e clínica da abordagem."),
    ]

    for i, (titulo, texto) in enumerate(pontos):
        col = i % 2
        row = i // 2
        x = Inches(0.6 + col * 6.4)
        y = Inches(1.7 + row * 2.6)
        rect(s, x, y, Inches(6.0), Inches(2.4), AZUL_CLARO)
        rect(s, x, y, Inches(6.0), Inches(0.38), VERDE_SUAVE)
        caixa_texto(s, titulo, x + Inches(0.12), y + Inches(0.05),
                    Inches(5.8), Inches(0.32),
                    tamanho=12, cor=BRANCO, negrito=True)
        caixa_texto(s, texto, x + Inches(0.12), y + Inches(0.45),
                    Inches(5.8), Inches(1.85),
                    tamanho=11, cor=CINZA_ESCURO)

    numero_slide(s, total - 2, total)
    return s


def slide_referencias(prs, total):
    s = slide_em_branco(prs)
    fundo(s, BRANCO)

    rect(s, Inches(0), Inches(0), LARGURA, Inches(1.4), AZUL_ESCURO)
    caixa_texto(s, "Referências Bibliográficas", Inches(0.7), Inches(0.4),
                Inches(11.0), Inches(0.7),
                tamanho=28, cor=BRANCO, negrito=True)

    refs = [
        "ROGERS, C. R. Tornar-se Pessoa. São Paulo: Martins Fontes, 2009.",
        "ROGERS, C. R.; KINGET, G. M. Psicoterapia e Relações Humanas. Belo Horizonte: Interlivros, 1975.",
        "MOREIRA, V. Clínica humanista-fenomenológica: estudos em psicoterapia e psicopatologia crítica. São Paulo: Annablume, 2009.",
        "WOOD, J. K. et al. Abordagem Centrada na Pessoa: na prática. São Paulo: EPU, 2010.",
        "CURY, V. E. Psicoterapia centrada na pessoa: de Rogers à contemporaneidade. Campinas: PUCCAMP, 2020.",
        "ZÉIA, E. (org.). Psicologia Humanista e Abordagem Centrada na Pessoa. São Paulo: DVS Editora, 2018.",
        "[Adicionar demais referências utilizadas na disciplina]",
    ]

    for i, ref in enumerate(refs):
        cor = CINZA_ESCURO if i < len(refs) - 1 else CINZA_MEDIO
        ital = i == len(refs) - 1
        caixa_texto(s, ref,
                    Inches(0.7), Inches(1.65 + i * 0.73),
                    Inches(12.0), Inches(0.65),
                    tamanho=11, cor=cor, italico=ital)
        if i < len(refs) - 1:
            rect(s, Inches(0.7), Inches(1.65 + i * 0.73 + 0.58),
                 Inches(12.0), Emu(1), AZUL_CLARO)

    numero_slide(s, total - 1, total)
    return s


def slide_encerramento(prs, total):
    s = slide_em_branco(prs)
    fundo(s, AZUL_ESCURO)

    caixa_texto(s,
                '"Quando alguém é ouvido com plena compreensão, '
                'pode perceber seu mundo de uma nova forma\ne avançar."',
                Inches(1.5), Inches(1.8),
                Inches(10.3), Inches(2.2),
                tamanho=22, cor=BRANCO, italico=True, alinhamento=PP_ALIGN.CENTER)

    caixa_texto(s, "— Carl Rogers",
                Inches(1.5), Inches(3.9),
                Inches(10.3), Inches(0.5),
                tamanho=14, cor=AZUL_CLARO, alinhamento=PP_ALIGN.CENTER)

    rect(s, Inches(4.5), Inches(4.6), Inches(4.3), Emu(2), AZUL_CLARO)

    caixa_texto(s, "Obrigado(a)!",
                Inches(1.5), Inches(5.0),
                Inches(10.3), Inches(0.8),
                tamanho=28, cor=BRANCO, negrito=True, alinhamento=PP_ALIGN.CENTER)

    caixa_texto(s, "[Instituição]   •   [Curso]   •   [Ano]",
                Inches(1.5), Inches(5.9),
                Inches(10.3), Inches(0.5),
                tamanho=12, cor=AZUL_CLARO, alinhamento=PP_ALIGN.CENTER)

    numero_slide(s, total, total, cor=AZUL_CLARO)
    return s


# ─── Conteúdo das perguntas ───────────────────────────────────────────────────

PERGUNTAS = [
    {
        "numero": 1,
        "titulo": "Por que escolher a ACP como linha de atuação?",
        "resposta": (
            "A escolha pela Abordagem Centrada na Pessoa surgiu de uma identificação profunda "
            "com sua visão de ser humano — a percepção do outro como um ser dotado de potencial "
            "para resolver suas próprias questões, não alguém que precisa ser 'consertado' de fora.\n\n"
            "Havia uma proximidade natural com os valores da abordagem, que também dialogavam com "
            "outras influências filosóficas e existenciais. O contato com a logoterapia, por exemplo, "
            "reforçou essa afinidade. O profissional sentiu que esses valores não eram apenas "
            "técnicos — eram parte da sua própria forma de enxergar o mundo e as relações."
        ),
        "cor": AZUL_ESCURO,
        "nota": "A escolha de abordagem em psicologia frequentemente reflete a visão de mundo do próprio terapeuta.",
    },
    {
        "numero": 2,
        "titulo": "Como explicaria a ACP para quem nunca ouviu falar?",
        "resposta": (
            "É uma abordagem que, para quem não a conhece, pode parecer simples — \"é só ouvir\" —, "
            "mas carrega uma complexidade e profundidade consideráveis.\n\n"
            "Em palavras acessíveis: é uma forma de acompanhar o outro, na qual a pessoa é vista como "
            "plena de potencial para lidar com suas próprias questões. O terapeuta não é o especialista "
            "que vai resolver os problemas do cliente; é alguém que está ao lado, que encoraja, "
            "que acompanha e ajuda a encontrar caminhos.\n\n"
            "\"Você tem toda a capacidade para lidar com isso. Alguém precisa estar ao seu lado para "
            "te acompanhar, te encorajar e te auxiliar a encontrar esses caminhos.\"\n\n"
            "A relação terapêutica em si é o principal instrumento de mudança — e essa mudança "
            "se estende para além do consultório."
        ),
        "cor": VERDE_SUAVE,
    },
    {
        "numero": 3,
        "titulo": "Quais demandas aparecem com mais frequência no consultório?",
        "resposta": (
            "As demandas mais comuns, em ordem de frequência:\n\n"
            "  1.  Questões de relacionamento afetivo\n\n"
            "  2.  Questões de trabalho e carreira\n\n"
            "  3.  Questões familiares\n\n"
            "  4.  Questões de propósito e sentido de vida\n\n"
            "Em um contexto específico, surgem também muito questões ligadas ao significado, "
            "ao sentido da existência — uma demanda crescente na contemporaneidade."
        ),
        "cor": AZUL_ESCURO,
        "nota": "Questões de propósito de vida têm crescido nas clínicas humanistas, especialmente entre jovens adultos.",
    },
    {
        "numero": 4,
        "titulo": "Como a empatia influencia o processo terapêutico?",
        "resposta": (
            "A empatia é total na ACP — ela é uma das três condições básicas da abordagem, "
            "ao lado da aceitação incondicional positiva e da congruência/autenticidade.\n\n"
            "Sem empatia, não é possível acessar o que a pessoa está vivenciando para poder "
            "dialogar genuinamente com ela. A empatia permite um contato real com o mundo "
            "interno do cliente, criando a base para o trabalho conjunto.\n\n"
            "\"Sem empatia, não teríamos como acessar o que a pessoa está vivendo "
            "e trabalhar junto com ela.\"\n\n"
            "É importante notar que a empatia rogeriana vai além da simpatia ou compaixão: "
            "é a capacidade de sentir o mundo do cliente como se fosse o próprio, "
            "sem perder o 'como se'."
        ),
        "cor": VERDE_SUAVE,
        "nota": "Rogers diferenciou empatia de simplesmente 'sentir junto': é compreender o interior do outro sem se perder nele.",
    },
    {
        "numero": 5,
        "titulo": "É difícil manter a aceitação incondicional positiva?",
        "resposta": (
            "Sim — especialmente diante de relatos que vão contra as próprias convicções do terapeuta. "
            "Quando o cliente apresenta uma visão oposta à do profissional, é natural que surja um "
            "esforço maior para sustentar a aceitação.\n\n"
            "Nesses momentos, a congruência se torna fundamental: é necessário reconhecer internamente "
            "que aquilo é difícil para mim, mas ainda assim praticar a aceitação genuína — não como "
            "fingimento ou postura forçada.\n\n"
            "\"Não se trata de fingir que aceito. É perceber que é difícil para mim, "
            "e ainda assim acolher a pessoa como ela é.\"\n\n"
            "A aceitação incondicional não significa concordância com os atos do cliente, "
            "mas sim o acolhimento da pessoa em sua totalidade."
        ),
        "cor": AZUL_ESCURO,
        "nota": "A supervisão clínica é essencial para trabalhar os limites pessoais do terapeuta na prática da aceitação incondicional.",
    },
    {
        "numero": 6,
        "titulo": "Como a autenticidade do terapeuta interfere na relação?",
        "resposta": (
            "A autenticidade — ou congruência — é uma das condições centrais da ACP. "
            "Significa que o terapeuta não assume uma 'fachada' profissional: ele está em "
            "contato genuíno com o que está sentindo.\n\n"
            "Quando julgado necessário ao processo terapêutico, o profissional compartilha "
            "com o cliente o que está percebendo ou sentindo. Quando não, guarda internamente "
            "— mas permanece presente, sem fingimento.\n\n"
            "A relação terapêutica na ACP se baseia nessa autenticidade: é uma relação "
            "real, não uma performance técnica. O que o terapeuta genuinamente é e sente "
            "na sessão faz parte do instrumento terapêutico."
        ),
        "cor": VERDE_SUAVE,
    },
    {
        "numero": 7,
        "titulo": "Existe risco do paciente sentir falta de direcionamento?",
        "resposta": (
            "Esse é um mal-entendido comum sobre a ACP. A abordagem não é 'sem estrutura' "
            "nem passiva — ela busca direção junto com a pessoa, a partir daquilo que ela traz.\n\n"
            "Quando um cliente pergunta \"o que eu preciso fazer?\", isso não é ignorado: "
            "torna-se material de trabalho terapêutico. A pessoa tem capacidade própria "
            "para encontrar seu caminho — e essa crença é central na ACP.\n\n"
            "\"Não é que vamos ficar parados esperando a pessoa resolver tudo sozinha. "
            "A gente ajuda a encontrar — mas a partir do que ela traz.\"\n\n"
            "A não-diretividade não é inércia: é respeito ao ritmo e à autonomia do cliente."
        ),
        "cor": AZUL_ESCURO,
    },
    {
        "numero": 8,
        "titulo": "Como a ACP lida com sofrimento intenso?",
        "resposta": (
            "A ACP se beneficia de bases filosóficas robustas — fenomenologia, existencialismo "
            "e outras correntes — que a capacitam a trabalhar com sofrimentos intensos como "
            "ansiedade severa, depressão e luto.\n\n"
            "Em quadros de sofrimento extremo (incluindo questões psicóticas), há frequentemente "
            "uma quebra de contato da pessoa consigo mesma e com a realidade. As características "
            "da ACP — aliadas às bases filosóficas — buscam estabilizar essa conexão.\n\n"
            "O espaço terapêutico se torna um lugar onde a pessoa pode ser exatamente como é, "
            "incluindo sua ansiedade e sua dor, sem julgamento. Isso por si só já possibilita "
            "movimentos de reconexão consigo mesma.\n\n"
            "A abordagem não fecha os olhos para a contemporaneidade — dialoga com ela."
        ),
        "cor": VERDE_SUAVE,
        "nota": "A ACP dialoga com outras abordagens quando necessário, sem perder sua identidade teórica.",
    },
    {
        "numero": 9,
        "titulo": "Qual o maior desafio no trabalho clínico humanista?",
        "resposta": (
            "O maior desafio é conseguir acompanhar cada pessoa no seu próprio ritmo e estilo — "
            "sem perder a essência da abordagem.\n\n"
            "Alguns clientes são muito racionais: é fácil entender cognitivamente o que trazem, "
            "mas difícil acessar a parte emocional. Outros são extremamente emocionais: "
            "é necessário um grande esforço para encontrá-los também no plano racional.\n\n"
            "\"Entender o estilo de cada pessoa, o ritmo de cada uma, e se sintonizar com "
            "cada um de forma diferente — sem perder a identidade da ACP.\"\n\n"
            "Cada pessoa demanda uma forma diferente de acompanhamento. Esse é, ao mesmo "
            "tempo, o maior desafio e uma das mais ricas aprendizagens do trabalho clínico."
        ),
        "cor": AZUL_ESCURO,
    },
    {
        "numero": 10,
        "titulo": "Como perceber quando o paciente entra em contato genuíno consigo mesmo?",
        "resposta": (
            "Na ACP, isso é chamado de movimento de congruência — quando há uma aproximação "
            "entre o self ideal (quem a pessoa gostaria de ser) e o self real (quem ela é hoje).\n\n"
            "No início, a fala muitas vezes vem desconectada: a pessoa descreve quem gostaria "
            "de ser, mas não reconhece isso em si mesma na vida cotidiana.\n\n"
            "Com o tempo, quando a congruência aumenta, observa-se:\n\n"
            "  •  Fala mais espontânea e direta\n"
            "  •  Maior presença emocional\n"
            "  •  Reconhecimento da própria responsabilidade\n"
            "  •  Movimentos concretos de mudança além do consultório\n\n"
            "É um processo gradual, percebido tanto pelo terapeuta quanto — progressivamente "
            "— pelo próprio cliente."
        ),
        "cor": VERDE_SUAVE,
    },
    {
        "numero": 11,
        "titulo": "Existe algum caso ou experiência clínica marcante?",
        "resposta": (
            "Uma sessão planejada para durar uma hora precisou ser estendida para duas horas. "
            "A pessoa chegou com uma demanda de ideação suicida — o que exigiu que a sessão "
            "transcorresse em um ritmo completamente diferente do previsto.\n\n"
            "O profissional percebeu que, havendo disponibilidade interior e externa, "
            "seria necessário prolongar o tempo. Tratava-se do último horário do dia, "
            "o que permitiu essa flexibilidade.\n\n"
            "\"Esse caso exigiu tudo isso: flexibilidade de horário e, principalmente, "
            "disponibilidade interior para continuar presente.\"\n\n"
            "A experiência reforçou que o processo terapêutico não pode ser inteiramente "
            "planejado — e que a presença genuína do terapeuta é o que sustenta os momentos "
            "mais delicados."
        ),
        "cor": AZUL_ESCURO,
        "nota": "A ACP preconiza que o terapeuta deve estar plenamente disponível — interior e externamente — para acompanhar o cliente.",
    },
    {
        "numero": 12,
        "titulo": "Como a desconexão emocional afeta a construção da identidade?",
        "resposta": (
            "Desde a infância, somos condicionados por relações que não são incondicionais. "
            "Quando nos ensinam — explícita ou implicitamente — que não devemos sentir certas "
            "coisas, começamos a dissociar o que sentimos do que 'deveríamos' sentir.\n\n"
            "Exemplo: uma criança que está com dor e chora, mas é repreendida ('não é para chorar'), "
            "aprende a suspender o que sente para atender à expectativa do adulto. "
            "Começa a questionar a própria percepção da realidade.\n\n"
            "Esse padrão se perpetua: em relações futuras, a pessoa pode se anular, "
            "suprimir emoções e buscar ser quem os outros esperam — em vez de quem ela é.\n\n"
            "\"A identidade se constrói — ou se fragmenta — nas relações. "
            "E quando essas relações exigem que a gente deixe de ser o que é, "
            "a desconexão começa.\" — esse é o nó que a ACP busca desatar."
        ),
        "cor": VERDE_SUAVE,
        "nota": "Conceito central: 'condições de valor' — quando só somos aceitos se atendermos a certas condições externas.",
    },
    {
        "numero": 13,
        "titulo": "Como a ACP contribui para o cuidado emocional na sociedade atual?",
        "resposta": (
            "Em uma sociedade acelerada e produtivista, que valoriza soluções rápidas e "
            "padronizadas, a ACP age como uma resistência ativa: busca a atenção individualizada.\n\n"
            "Enquanto o mundo contemporâneo tende a oferecer respostas que funcionam 'para a "
            "maioria', a ACP pergunta: o que é efetivo e potente para esta pessoa específica?\n\n"
            "\"A sociedade busca orientações que sejam válidas para o grande grupo. "
            "A ACP vai na direção oposta: olha para aquilo que faz sentido para aquela pessoa.\"\n\n"
            "Essa postura é, em si mesma, um ato político — de resistência à homogeneização "
            "do sofrimento e do cuidado emocional."
        ),
        "cor": AZUL_ESCURO,
    },
    {
        "numero": 14,
        "titulo": "Que aprendizados seus pacientes trouxeram para sua própria vida?",
        "resposta": (
            "O profissional relatou que nenhum atendimento foi sem aprendizado. "
            "Um dos mais significativos veio dos atendimentos de casal.\n\n"
            "Casado há pouco tempo, ele aprende constantemente ao acompanhar casais com mais "
            "anos de convivência. Ouvir suas histórias, desafios e estratégias de relação "
            "o auxilia a olhar para o próprio relacionamento com mais consciência.\n\n"
            "\"Todos os pacientes me ensinaram algo. Os casais, especialmente, "
            "me ensinam a olhar para o meu próprio relacionamento de um ângulo diferente.\"\n\n"
            "Isso ilustra um princípio humanista: a relação terapêutica é bidirecional — "
            "também o terapeuta é transformado pelo encontro genuíno."
        ),
        "cor": VERDE_SUAVE,
    },
    {
        "numero": 15,
        "titulo": "Que conselho daria a estudantes de psicologia interessados na ACP?",
        "resposta": (
            "  1.  Busque o máximo de contato com a abordagem por múltiplos canais — livros, "
            "podcasts, conteúdo online e presença em comunidades da ACP.\n\n"
            "  2.  Faça o seu próprio processo terapêutico. Vivenciar a ACP 'na pele' é "
            "insubstituível para compreendê-la de dentro.\n\n"
            "  3.  Participe de grupos de encontro (grupos experienciais) — espaços onde a "
            "abordagem é vivida, não apenas estudada.\n\n"
            "  4.  Busque supervisão com profissionais experientes na abordagem.\n\n"
            "  5.  Mantenha-se conectado à comunidade: o isolamento profissional "
            "pode enfraquecer a prática e desanimar a caminhada.\n\n"
            "\"A ACP não se aprende apenas nos livros. Ela é uma forma de ser — "
            "e isso se aprende na relação, na vivência.\""
        ),
        "cor": AZUL_ESCURO,
    },
    {
        "numero": 16,
        "titulo": "Qual livro ou autor é essencial para compreender a ACP?",
        "resposta": (
            "O profissional destacou com entusiasmo os trabalhos de autores brasileiros e internacionais:\n\n"
            "  •  Laura [Zétola / Matunes] — professora da PUC-Campinas: obra que apresenta a "
            "história e os paradigmas da abordagem em linguagem acessível e contemporânea.\n\n"
            "  •  Vera Cury — pesquisadora do Focusing e da ACP, ligada à PUC-Campinas.\n\n"
            "  •  Edson Zéia e Vanessa Dias — referências na ACP contemporânea no Brasil.\n\n"
            "  •  John K. Wood — obra 'O Mundo Íntimo' (também referido como 'Sim'), "
            "traz as bases filosóficas da abordagem com profundidade.\n\n"
            "  •  Carl Rogers — 'Tornar-se Pessoa' (On Becoming a Person) — a obra clássica, "
            "ponto de partida incontornável para qualquer estudante da ACP.\n\n"
            "A sugestão varia conforme o foco do estudante: história da abordagem, "
            "prática clínica contemporânea ou bases filosóficas."
        ),
        "cor": VERDE_SUAVE,
        "nota": "Verificar grafia completa e edição dos autores citados. A transcrição apresenta alguns nomes com possíveis variações.",
    },
    {
        "numero": 17,
        "titulo": "O que mais te encanta no trabalho clínico dentro da ACP?",
        "resposta": (
            "Acompanhar o crescimento da pessoa. Ver alguém que chegou ao consultório em um "
            "determinado ponto de sofrimento ou confusão e, depois de um tempo em processo, "
            "fazer movimentos concretos e significativos na própria vida.\n\n"
            "\"99% do que acontece é porque aquela pessoa tem esse potencial. "
            "Nossa presença é apenas um espelho, um espaço de escuta. "
            "Isso é um exercício constante de humildade.\"\n\n"
            "O terapeuta como espelho — não como protagonista. Às vezes, uma fala aparentemente "
            "simples na sessão ajuda o cliente a tomar uma decisão que transforma sua vida.\n\n"
            "É isso que move. É isso que faz continuar. E é isso que torna o trabalho dentro "
            "da ACP, ao mesmo tempo, profundamente humano e profundamente encantador."
        ),
        "cor": AZUL_ESCURO,
    },
]


# ─── Montagem da apresentação ─────────────────────────────────────────────────

def gerar_apresentacao(caminho_saida: str):
    prs = nova_apresentacao()

    TOTAL = 4 + len(PERGUNTAS) + 3   # capa + agenda + intro + entrevistado + perguntas + conclusao + refs + encerramento

    slide_capa(prs)
    slide_agenda(prs, TOTAL)
    slide_introducao(prs, TOTAL)
    slide_entrevistado(prs, TOTAL)

    for i, p in enumerate(PERGUNTAS):
        slide_pergunta(
            prs,
            numero_slide_val=5 + i,
            total=TOTAL,
            numero_q=p["numero"],
            pergunta=p["titulo"],
            resposta=p["resposta"],
            cor_topo=p["cor"],
            nota=p.get("nota"),
        )

    slide_conclusao(prs, TOTAL)
    slide_referencias(prs, TOTAL)
    slide_encerramento(prs, TOTAL)

    prs.save(caminho_saida)
    print(f"OK - Apresentacao salva em: {caminho_saida}")
    print(f"  Total de slides: {len(prs.slides)}")


if __name__ == "__main__":
    import os
    pasta = r"g:\Outros computadores\Meu computador\Controle Base\Projetos, Robos e Automação\Projetos Git\Projetos Extras (Portfolio)\OCR"
    saida = os.path.join(pasta, "Entrevista_ACP_Apresentacao.pptx")
    gerar_apresentacao(saida)
