"""
Fluxo Operacional RG 2.0 — Mob2Con
Fluxo vertical completo: Comercial fecha → Sistematica → MobConnect →
Promotor em campo → Monitoramento (3 cenarios) → KPI Semanal →
Central de Analise (N1-N4) → Prestacao de Contas → Financeiro
Saida: mari2/fluxo_operacional_rg2.png
"""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, Polygon
import os

# PALETA
OR   = '#E87228'
OR_L = '#FEF0E6'
GR   = '#2E7D32'
GR_L = '#E8F5E9'
GR2  = '#5CB85C'
BL   = '#1B3A6B'
BL_L = '#E3EAF6'
PU   = '#7B3FA0'
PU_L = '#F3EAF9'
YL   = '#F9E79F'
YL_D = '#B8860B'
RD   = '#C62828'
RD_L = '#FFCCCC'
AM   = '#FF8F00'
AM_L = '#FFF3E0'
WH   = '#FFFFFF'
BK   = '#1A1A1A'
MG   = '#555555'
SL   = '#CCCCCC'
LG   = '#F5F5F5'

DPI = 180
FW, FH = 20, 42
fig, ax = plt.subplots(figsize=(FW, FH), dpi=DPI)
ax.set_xlim(0, FW)
ax.set_ylim(0, FH)
ax.set_aspect('equal')
ax.axis('off')
fig.patch.set_facecolor(WH)
ax.set_facecolor(WH)

# HELPERS
def rbox(cx, cy, w, h, fc=WH, ec=MG, lw=1.2, r=0.15, zorder=3):
    bx, by = cx - w/2, cy - h/2
    p = FancyBboxPatch((bx, by), w, h,
                       boxstyle=f'round,pad=0.04,rounding_size={r}',
                       facecolor=fc, edgecolor=ec, linewidth=lw, zorder=zorder)
    ax.add_patch(p)

def diam(cx, cy, hw, hh, fc=YL, ec=YL_D, lw=1.2, zorder=3):
    pts = [(cx, cy+hh), (cx+hw, cy), (cx, cy-hh), (cx-hw, cy)]
    ax.add_patch(Polygon(pts, closed=True, facecolor=fc, edgecolor=ec,
                         linewidth=lw, zorder=zorder))

def lbl(cx, cy, text, size=9, color=BK, bold=False, italic=False, zorder=6, ha='center'):
    ax.text(cx, cy, text, fontsize=size, color=color,
            fontweight='bold' if bold else 'normal',
            fontstyle='italic' if italic else 'normal',
            ha=ha, va='center', multialignment='center', zorder=zorder)

def arr(x1, y1, x2, y2, color=BK, lw=1.4, zorder=5):
    ax.annotate('', xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle='->', color=color, lw=lw,
                                mutation_scale=11), zorder=zorder)

def line(x1, y1, x2, y2, color=SL, lw=1.0, ls='-', zorder=2):
    ax.plot([x1, x2], [y1, y2], color=color, lw=lw, linestyle=ls, zorder=zorder)

def section_header(cx, cy, w, h, fc, text, sub='', zorder=4):
    bx, by = cx - w/2, cy - h/2
    ax.add_patch(FancyBboxPatch((bx, by), w, h,
                 boxstyle='round,pad=0.06,rounding_size=0.2',
                 facecolor=fc, edgecolor='none', zorder=zorder))
    offset = 0.12 if sub else 0
    lbl(cx, cy + offset, text, size=11, color=WH, bold=True, zorder=zorder+1)
    if sub:
        lbl(cx, cy - 0.18, sub, size=7.5, color='#FFFFFFCC', zorder=zorder+1, italic=True)

def gap_box(cx, cy, w, h, text, sub=''):
    rbox(cx, cy, w, h, fc=RD_L, ec=RD, lw=1.5, r=0.13)
    offset = 0.12 if sub else 0
    lbl(cx, cy + offset, text, size=8, color=RD, bold=True)
    if sub:
        lbl(cx, cy - 0.16, sub, size=7, color=RD)

def lbl_side(x, y, text, align='left', color=MG, size=7.5):
    ax.text(x, y, text, fontsize=size, color=color, ha=align, va='center',
            fontstyle='italic', zorder=6)

# CX do fluxo principal
CX = FW / 2
BW  = 9.5   # largura caixa principal
BH  = 1.0   # altura caixa principal
GAP = 0.7   # espaco entre caixas

# ─────────────────────────────────────────────────────────
# TÍTULO
# ─────────────────────────────────────────────────────────
ty = FH - 1.1
ax.add_patch(FancyBboxPatch((0.3, ty - 0.55), FW - 0.6, 1.1,
             boxstyle='round,pad=0.05,rounding_size=0.15',
             facecolor=BL, edgecolor='none', zorder=3))
lbl(CX, ty, 'PROCESSO OPERACIONAL  RG 2.0', size=16, color=WH, bold=True)
lbl(CX, ty - 0.35, 'Mob2Con  |  Fluxo completo: do fechamento comercial ao relatorio financeiro',
    size=8.5, color='#AABBDD', italic=True)

# ─────────────────────────────────────────────────────────
# BLOCO 1 — ENTRADA: Comercial fecha no HubSpot
# ─────────────────────────────────────────────────────────
y = FH - 2.7
section_header(CX, y, BW + 1.5, 0.7, OR, 'ENTRADA DO PROCESSO',
               'Comercial fecha negociacao no HubSpot')

y -= 1.0
rbox(CX, y, BW, BH, fc=OR_L, ec=OR, lw=1.8)
lbl(CX, y + 0.18, 'Comercial fecha negociacao no HubSpot', size=10, color=OR, bold=True)
lbl(CX, y - 0.18, 'Fornecedor  +  Verba  +  Produto/Escopo  +  Servicos extras', size=8, color=MG)

arr(CX, y - BH/2, CX, y - BH/2 - GAP + 0.1)

# ─────────────────────────────────────────────────────────
# BLOCO 2 — SISTEMATICA
# ─────────────────────────────────────────────────────────
y -= BH + GAP
section_header(CX, y + BH*0.5 + 0.55, BW + 1.5, 0.6, GR, 'SISTEMATICA')

rbox(CX, y, BW, BH * 1.3, fc=GR_L, ec=GR, lw=1.8)
lbl(CX, y + 0.28, 'Recebe dados do fechamento', size=10, color=GR, bold=True)
lbl(CX, y + 0.00, 'Calcula horas disponíveis:', size=8.5, color=BK)
lbl(CX, y - 0.25, 'Verba ÷ R$ 45  =  Horas Disponiveis', size=10, color=GR, bold=True)

# Exemplo caixa lateral
ex_x = CX + BW/2 + 0.2
ex_y = y
rbox(ex_x + 1.8, ex_y, 3.2, 0.9, fc=YL, ec=YL_D, lw=1.2, r=0.12)
lbl(ex_x + 1.8, ex_y + 0.15, 'Exemplo:', size=8, color=YL_D, bold=True)
lbl(ex_x + 1.8, ex_y - 0.15, 'R$ 9.000 ÷ 45 = 200 horas', size=8.5, color=BK)
line(CX + BW/2, ex_y, ex_x + 0.2, ex_y, color=YL_D, lw=1.0, ls='--')

y2 = y - BH*0.65 - 0.15
gap_box(CX, y2, BW, 0.6,
        '[GAP CRITICO] Calculo feito em planilha separada — nao automatizado',
        'Requer intervencao diaria: absenteismo, troca de fornecedor, saida de cobertura')

arr(CX, y2 - 0.3, CX, y2 - 0.3 - GAP + 0.1)

# ─────────────────────────────────────────────────────────
# BLOCO 3 — MOBCONNECT
# ─────────────────────────────────────────────────────────
y = y2 - 0.3 - GAP
section_header(CX, y + BH*0.5 + 0.55, BW + 1.5, 0.6, BL, 'MOBCONNECT — Distribuicao de Atividades')

rbox(CX, y, BW, BH * 1.2, fc=BL_L, ec=BL, lw=1.8)
lbl(CX, y + 0.26, 'Atividades parametrizadas no MobConnect', size=10, color=BL, bold=True)
lbl(CX, y - 0.02, 'Quem atende  +  Quais lojas  +  Quais fornecedores', size=9, color=BK)
lbl(CX, y - 0.26, 'Integracao: sistematica RG → MobConnect → campo', size=8, color=MG, italic=True)

arr(CX, y - BH*0.6, CX, y - BH*0.6 - GAP + 0.1)

# ─────────────────────────────────────────────────────────
# BLOCO 4 — PROMOTOR EM CAMPO
# ─────────────────────────────────────────────────────────
y = y - BH*0.6 - GAP
section_header(CX, y + BH*0.5 + 0.55, BW + 1.5, 0.6, GR2, 'EXECUCAO EM CAMPO')

rbox(CX, y, BW, BH, fc=GR_L, ec=GR2, lw=1.8)
lbl(CX, y + 0.18, 'Promotor executa atividades em campo', size=10, color=GR, bold=True)
lbl(CX, y - 0.18, 'Dados capturados via MobControl  (integracao rede-MOB)', size=8.5, color=MG)

arr(CX, y - BH/2, CX, y - BH/2 - GAP + 0.1)

# ─────────────────────────────────────────────────────────
# BLOCO 5 — MONITORAMENTO / 3 CENARIOS
# ─────────────────────────────────────────────────────────
y = y - BH/2 - GAP
section_header(CX, y + BH*0.5 + 0.55, BW + 1.5, 0.6, PU, 'MONITORAMENTO — Horas Entregues vs. Vendidas')

rbox(CX, y, BW, BH * 0.85, fc=PU_L, ec=PU, lw=1.8)
lbl(CX, y + 0.14, 'Metrica central: Horas ENTREGUES  vs.  Horas VENDIDAS', size=10, color=PU, bold=True)
lbl(CX, y - 0.18, 'Report semanal para Head RG: redes abaixo + acoes + mudancas', size=8, color=MG)

# 3 cenários em colunas
CEN_Y = y - BH*0.43 - 0.25
CEN_H = 2.2
CEN_W = 5.5

# Linha trunk para 3 cenários
arr(CX, y - BH*0.43 - 0.05, CX, CEN_Y + CEN_H/2 + 0.3)
cen_hz = CEN_Y + CEN_H/2 + 0.3
line(CX - CEN_W - 0.7, cen_hz, CX + CEN_W + 0.7, cen_hz, color=SL, lw=1.2)

C_A = CX - CEN_W - 0.1
C_B = CX
C_C = CX + CEN_W + 0.1

for cx_c, col, hd, body, acoes in [
    (C_A, OR, 'CENARIO A\nEntregues > Vendidas',
     'Desconto excessivo na negociacao\n(problema COMERCIAL)',
     'Verificar horas ideais da lista\nComercial deve renegociar'),
    (C_B, RD, 'CENARIO B\nEntregues < Vendidas (Pontual)',
     'Absenteismo isolado do promotor\n[SEM ALERTA AUTOMATICO]',
     'Reposicao emergencial / hora extra\nCriar plano de acao com KPI'),
    (C_C, AM, 'CENARIO C\nEntregues < Vendidas (Recorrente)',
     'Problema estrutural de equipe',
     'Revisao completa da equipe\nEscalacao para Head RG'),
]:
    ax.add_patch(FancyBboxPatch((cx_c - CEN_W/2, CEN_Y - CEN_H/2),
                 CEN_W, CEN_H,
                 boxstyle='round,pad=0.05,rounding_size=0.15',
                 facecolor=WH, edgecolor=col, linewidth=1.8, zorder=3))
    # Header color band
    ax.add_patch(FancyBboxPatch((cx_c - CEN_W/2, CEN_Y + CEN_H/2 - 0.72),
                 CEN_W, 0.72,
                 boxstyle='round,pad=0.03,rounding_size=0.12',
                 facecolor=col, edgecolor='none', zorder=4))
    lbl(cx_c, CEN_Y + CEN_H/2 - 0.36, hd, size=8.5, color=WH, bold=True)
    lbl(cx_c, CEN_Y + 0.18, body, size=8, color=BK)
    lbl(cx_c, CEN_Y - 0.52, 'Acao:', size=7.5, color=col, bold=True)
    lbl(cx_c, CEN_Y - 0.82, acoes, size=7.5, color=MG)
    arr(cx_c, cen_hz, cx_c, CEN_Y + CEN_H/2, color=col, lw=1.1)

# Seta de saída dos cenários
arr(CX, CEN_Y - CEN_H/2 - 0.05, CX, CEN_Y - CEN_H/2 - GAP + 0.1)

# ─────────────────────────────────────────────────────────
# BLOCO 6 — KPI SEMANAL
# ─────────────────────────────────────────────────────────
y = CEN_Y - CEN_H/2 - GAP
section_header(CX, y + BH*0.5 + 0.55, BW + 1.5, 0.6, BL, 'KPI SEMANAL PARA HEAD RG')

rbox(CX, y, BW, BH * 1.1, fc=BL_L, ec=BL, lw=1.8)
lbl(CX, y + 0.28, 'Relatorio semanal — Head RG 2.0', size=10, color=BL, bold=True)
lbl(CX, y + 0.00, 'Redes abaixo do contratado  +  Acoes realizadas', size=8.5, color=BK)
lbl(CX, y - 0.24, 'Mudancas na sistematica  +  Foco: horas e absenteismo', size=8, color=MG, italic=True)

arr(CX, y - BH*0.55, CX, y - BH*0.55 - GAP + 0.1)

# ─────────────────────────────────────────────────────────
# BLOCO 7 — CENTRAL DE ANALISE (N1-N4)
# ─────────────────────────────────────────────────────────
y = y - BH*0.55 - GAP
section_header(CX, y + BH*0.5 + 0.55, BW + 1.5, 0.6, PU, 'CENTRAL DE ANALISE  (Radar / Piloto)')

rbox(CX, y, BW, BH * 0.8, fc=PU_L, ec=PU, lw=1.8)
lbl(CX, y + 0.18, '[A CONTRATAR]  Central de Analise  —  Piloto/Radar', size=9.5, color=PU, bold=True)
lbl(CX, y - 0.18, 'Pre-requisito: dashboard de indicadores PRONTO antes de contratar', size=8, color=RD, italic=True)

# 4 nivéis em boxes compactas
niv_y = y - BH*0.4 - 0.2
NIV_W = 4.2
NIV_H = 0.9

for i, (nx, lv, obj, met) in enumerate([
    (CX - NIV_W*1.55, 'N1', 'REDE', 'Venda total  +  Ruptura  +  Absenteismo'),
    (CX - NIV_W*0.52, 'N2', 'LOJAS DA REDE', 'Performance por loja'),
    (CX + NIV_W*0.52, 'N3', 'FORNECEDOR NA REDE', 'Venda  +  Ruptura comercial'),
    (CX + NIV_W*1.55, 'N4', 'FORN. × LOJAS', 'Cruzamento de efetividade'),
]):
    ax.add_patch(FancyBboxPatch((nx - NIV_W/2, niv_y - NIV_H/2),
                 NIV_W, NIV_H, boxstyle='round,pad=0.04,rounding_size=0.12',
                 facecolor=PU_L, edgecolor=PU, linewidth=1.3, zorder=3))
    ax.add_patch(FancyBboxPatch((nx - NIV_W/2, niv_y - NIV_H/2),
                 0.7, NIV_H, boxstyle='round,pad=0.03,rounding_size=0.10',
                 facecolor=PU, edgecolor='none', zorder=4))
    lbl(nx - NIV_W/2 + 0.35, niv_y, lv, size=9, color=WH, bold=True)
    lbl(nx + 0.2, niv_y + 0.18, obj, size=8, color=PU, bold=True)
    lbl(nx + 0.2, niv_y - 0.15, met, size=7.5, color=MG)

# Frequências
freq_y = niv_y - NIV_H/2 - 0.2
FREQ_W = 5.8
FREQ_H = 0.85
line(CX - FREQ_W*1.4, freq_y, CX + FREQ_W*1.4, freq_y, color=SL, lw=0.8, ls='--')
for fx, ft, ftext, fcol in [
    (CX - FREQ_W, 'DIARIA', 'Farol vermelho → atua imediatamente\nEx: promotor faltou → reposicao no dia', GR),
    (CX, 'SEMANAL', 'Revisao por projeto · Acoes medio prazo\nReport Head RG: horas + absenteismo', BL),
    (CX + FREQ_W, 'MENSAL', 'Consolida resultados do periodo\nEntrada para Prestacao de Contas + Financeiro', PU),
]:
    rbox(fx, freq_y - FREQ_H/2 - 0.42, FREQ_W - 0.3, FREQ_H, fc=WH, ec=fcol, lw=1.3, r=0.12)
    lbl(fx, freq_y - FREQ_H/2 - 0.42 + 0.24, ft, size=8.5, color=fcol, bold=True)
    lbl(fx, freq_y - FREQ_H/2 - 0.42 - 0.14, ftext, size=7, color=MG)

arr(CX, freq_y - FREQ_H - 0.84 - 0.08, CX, freq_y - FREQ_H - 0.84 - GAP + 0.05)

# ─────────────────────────────────────────────────────────
# BLOCO 8 — PRESTACAO DE CONTAS
# ─────────────────────────────────────────────────────────
y = freq_y - FREQ_H - 0.84 - GAP
section_header(CX, y + BH*0.5 + 0.55, BW + 1.5, 0.6, OR, 'PRESTACAO DE CONTAS')

PC_W = 5.5
PC_H = 2.0

for px, ptitle, pcol, plines in [
    (CX - PC_W * 0.88,
     'PARA A REDE',
     GR,
     ['1. Visao geral do projeto',
      '2. Performance por loja',
      '3. Resultado por fornecedor',
      'Frequencia: mensal',
      '[RITUAL NAO DEFINIDO]  Resp: Mariliana']),
    (CX + PC_W * 0.88,
     'PARA FORNECEDORES',
     OR,
     ['GRANDES (80% fat.): reuniao presencial',
      '   Book + performance + fotos de campo',
      'PEQUENOS (20% fat.): book automatizado',
      '   Disparo mensal sem interacao humana',
      'Frequencia: mensal']),
]:
    ax.add_patch(FancyBboxPatch((px - PC_W/2, y - PC_H/2), PC_W, PC_H,
                 boxstyle='round,pad=0.05,rounding_size=0.15',
                 facecolor=WH, edgecolor=pcol, linewidth=1.8, zorder=3))
    ax.add_patch(FancyBboxPatch((px - PC_W/2, y + PC_H/2 - 0.6), PC_W, 0.6,
                 boxstyle='round,pad=0.03,rounding_size=0.12',
                 facecolor=pcol, edgecolor='none', zorder=4))
    lbl(px, y + PC_H/2 - 0.3, ptitle, size=9.5, color=WH, bold=True)
    for j, pl in enumerate(plines):
        col_t = RD if '[RITUAL' in pl else MG
        lbl(px, y + 0.35 - j * 0.36, pl, size=7.5, color=col_t, ha='center')

arr(CX, y - PC_H/2, CX, y - PC_H/2 - GAP + 0.1)

# ─────────────────────────────────────────────────────────
# BLOCO 9 — FINANCEIRO (4 apuracoes)
# ─────────────────────────────────────────────────────────
y = y - PC_H/2 - GAP
section_header(CX, y + BH*0.5 + 0.55, BW + 1.5, 0.6, BL, 'FINANCEIRO MENSAL — 4 Apuracoes')

FIN_ROWS = [
    ('#1', 'Resultados', 'Venda realizada vs. contratada\n(arrecadacao vs. despesas)'),
    ('#2', 'Gatilhos', 'Bonificacoes e penalidades\ncom fornecedores'),
    ('#3', 'Abatimentos NFs', 'Descontos nas notas de agencia\n(promotor que faltou + abatimentos rede)'),
    ('#4', 'Carta Mensal ao Fornecedor', 'Confirma valor a descontar + preve gatilhos\nAcompanha: book + fotos + performance'),
]
ROW_H = 0.85
FIN_TW = BW
fin_top = y + BH*0.5 + 0.1
for i, (num, titulo, det) in enumerate(FIN_ROWS):
    ry = fin_top - i * (ROW_H + 0.08)
    # Row bg
    bg = BL_L if i % 2 == 0 else WH
    ax.add_patch(FancyBboxPatch((CX - FIN_TW/2, ry - ROW_H/2), FIN_TW, ROW_H,
                 boxstyle='round,pad=0.03,rounding_size=0.10',
                 facecolor=bg, edgecolor=BL, linewidth=1.0, zorder=3))
    # Numero
    ax.add_patch(FancyBboxPatch((CX - FIN_TW/2, ry - ROW_H/2), 0.75, ROW_H,
                 boxstyle='round,pad=0.02,rounding_size=0.08',
                 facecolor=BL, edgecolor='none', zorder=4))
    lbl(CX - FIN_TW/2 + 0.375, ry, num, size=9, color=WH, bold=True)
    lbl(CX - FIN_TW/2 + 2.5, ry + 0.15, titulo, size=9, color=BL, bold=True, ha='center')
    lbl(CX + 1.5, ry - 0.16, det, size=7.5, color=MG, ha='center')

# Nota final
nota_y = fin_top - len(FIN_ROWS) * (ROW_H + 0.08) - 0.15
rbox(CX, nota_y - 0.3, FIN_TW, 0.65, fc=OR_L, ec=OR, lw=1.2, r=0.12)
lbl(CX, nota_y - 0.3 + 0.15, 'Financeiro MOB inclui o numero na prestacao de contas ao fornecedor', size=8, color=OR, bold=True)
lbl(CX, nota_y - 0.3 - 0.15, 'para nao gerar duvidas com a rede', size=7.5, color=MG, italic=True)

# SAIDA FINAL
saida_y = nota_y - 0.3 - 0.65 - 0.5
arr(CX, nota_y - 0.3 - 0.65/2 - 0.05, CX, saida_y + 0.45)
ax.add_patch(FancyBboxPatch((CX - 5.5, saida_y - 0.42), 11, 0.9,
             boxstyle='round,pad=0.05,rounding_size=0.15',
             facecolor=GR, edgecolor='none', zorder=3))
lbl(CX, saida_y + 0.08, 'CICLO CONCLUIDO — Relatorio mensal para Rede + Fornecedor + Head RG', size=10, color=WH, bold=True)
lbl(CX, saida_y - 0.22, 'Reinicia no proximo mes', size=8.5, color='#A5D6A7', italic=True)

# FOOTER
lbl(CX, 0.3,
    'Mob2Con  |  RG 2.0  |  Reuniao Operacional 26/05/2026  |  Processo Operacional Completo',
    size=8, color=MG)

# SALVAR
base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
out  = os.path.join(base, 'mari2', 'fluxo_operacional_rg2.png')
plt.tight_layout(pad=0.15)
plt.savefig(out, dpi=DPI, bbox_inches='tight', facecolor=WH)
plt.close()
print(f'[OK] Salvo: {out}')
