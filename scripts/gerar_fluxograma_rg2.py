"""
Fluxograma RG 2.0 — Processo Comercial (fiel ao PNG original mari2/)
Chevron headers · 7 swim lanes · cores exatas · arrows corretos
Sobreposicoes corrigidas — posicionamento absoluto por fase
Saida: mari2/fluxograma_processo_rg2.png
"""

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, Polygon
import os

# ── PALETA ────────────────────────────────────────────────────────────────────
OR_HDR  = '#E87228'
GR_HDR  = '#5CB85C'
GR2_HDR = '#2E7D32'
PU_HDR  = '#7B3FA0'

OR_BOX  = '#F5C08A'
GR_BOX  = '#C5E8C5'
GR_BOX2 = '#A3D9A3'
GR_HS   = '#B8E0B8'
PU_BOX  = '#D7BDE2'
YL_DIAM = '#F9E79F'
RD_BOX  = '#FFCCCC'

WH  = '#FFFFFF'
BK  = '#222222'
MG  = '#666666'
LG  = '#F5F5F5'
SEP = '#AAAAAA'
RD_LBL = '#C62828'

# ── FIGURA ────────────────────────────────────────────────────────────────────
DPI = 180
FW, FH = 34, 17
fig, ax = plt.subplots(figsize=(FW, FH), dpi=DPI)
ax.set_xlim(0, FW)
ax.set_ylim(0, FH)
ax.set_aspect('equal')
ax.axis('off')
fig.patch.set_facecolor(WH)
ax.set_facecolor(WH)

# ── LAYOUT ────────────────────────────────────────────────────────────────────
LW    = 1.65   # lane label width
CX0   = LW
CW    = FW - LW - 0.2

TITLE_H = 1.0
PHASE_H = 0.9
TOP_Y   = FH - TITLE_H
BOT_Y   = 0.5

# Phase boundaries: FASE1=17%, FASE2=50%, FASE3=14%, FASE4=19%
P1x0, P1x1 = CX0,              CX0 + CW * 0.17
P2x0, P2x1 = CX0 + CW * 0.17, CX0 + CW * 0.67
P3x0, P3x1 = CX0 + CW * 0.67, CX0 + CW * 0.81
P4x0, P4x1 = CX0 + CW * 0.81, CX0 + CW

# Phase centers
P1cx = (P1x0 + P1x1) / 2
P2cx = (P2x0 + P2x1) / 2
P3cx = (P3x0 + P3x1) / 2
P4cx = (P4x0 + P4x1) / 2

# Lane heights — aumentadas para evitar sobreposicao
L_H = [1.4, 1.7, 2.8, 2.1, 1.5, 1.6, 1.5]
L_NAMES = ['COMERCIAL\nRG',
           'KEY ACCOUNT\nNACIONAL',
           'KEY ACCOUNT\nREGIONAL',
           'IC',
           'FORNECEDOR',
           'REDE',
           'OUTRAS\nAREAS MOB']
L_LBL_C = [OR_HDR, GR_HDR, GR_HDR, OR_HDR, MG, RD_LBL, PU_HDR]

PHASE_TOP = TOP_Y - TITLE_H
lane_tops = []
y = PHASE_TOP - PHASE_H
for h in L_H:
    lane_tops.append(y)
    y -= h
lane_bots = [lane_tops[i] - L_H[i] for i in range(len(L_H))]
lane_mids = [(lane_tops[i] + lane_bots[i]) / 2 for i in range(len(L_H))]
TOTAL_BOT = lane_bots[-1]


# ── HELPERS ───────────────────────────────────────────────────────────────────
def filled_rect(x, y, w, h, fc, ec='none', lw=0, zorder=1):
    ax.add_patch(mpatches.Rectangle((x, y), w, h, facecolor=fc,
                                    edgecolor=ec, linewidth=lw, zorder=zorder))

def chevron(x0, x1, ytop, ybot, fc, point=0.4, notch=True, zorder=2):
    ymid = (ytop + ybot) / 2
    if notch:
        pts = [(x0, ytop), (x1, ytop), (x1+point, ymid),
               (x1, ybot), (x0, ybot), (x0+point, ymid)]
    else:
        pts = [(x0, ytop), (x1, ytop), (x1+point, ymid), (x1, ybot), (x0, ybot)]
    ax.add_patch(Polygon(pts, closed=True, facecolor=fc, edgecolor=WH,
                         linewidth=0.6, zorder=zorder))

def rbox(cx, cy, w, h, fc=WH, ec=MG, lw=0.9, r=0.11, zorder=3):
    ax.add_patch(FancyBboxPatch((cx - w/2, cy - h/2), w, h,
                 boxstyle=f'round,pad=0.03,rounding_size={r}',
                 facecolor=fc, edgecolor=ec, linewidth=lw, zorder=zorder))

def diam(cx, cy, hw, hh, fc=YL_DIAM, ec=MG, lw=0.9, zorder=3):
    pts = [(cx, cy+hh), (cx+hw, cy), (cx, cy-hh), (cx-hw, cy)]
    ax.add_patch(Polygon(pts, closed=True, facecolor=fc,
                         edgecolor=ec, linewidth=lw, zorder=zorder))

def txt(x, y, s, size=7, color=BK, ha='center', va='center',
        bold=False, italic=False, zorder=6):
    ax.text(x, y, s, fontsize=size, color=color, ha=ha, va=va,
            fontweight='bold' if bold else 'normal',
            fontstyle='italic' if italic else 'normal',
            multialignment='center' if ha == 'center' else 'left', zorder=zorder)

def arr(x1, y1, x2, y2, color=BK, lw=1.1, zorder=5):
    ax.annotate('', xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle='->', color=color,
                                lw=lw, mutation_scale=9), zorder=zorder)

def line(x1, y1, x2, y2, color=SEP, lw=0.7, ls='--', zorder=2):
    ax.plot([x1, x2], [y1, y2], color=color, lw=lw, linestyle=ls, zorder=zorder)

def lbl_branch(x, y, text, color=BK, size=6):
    txt(x, y, text, size=size, color=color, bold=True)


# ── TITLE ─────────────────────────────────────────────────────────────────────
filled_rect(0, TOP_Y - TITLE_H, FW, TITLE_H, WH)
ax.add_patch(FancyBboxPatch((0.2, TOP_Y - TITLE_H + 0.08), FW - 0.4, TITLE_H - 0.16,
             boxstyle='round,pad=0.05,rounding_size=0.1',
             facecolor='#1B3A6B', edgecolor='none', zorder=2))
txt(FW/2, TOP_Y - TITLE_H/2,
    'RG 2.0  –  Processo Comercial  (Proposta simplificada)',
    size=18, bold=True, color=WH)

# ── PHASE CHEVRONS ────────────────────────────────────────────────────────────
yph_top = PHASE_TOP
yph_bot = PHASE_TOP - PHASE_H
tip = 0.4

chevron(P1x0,        P1x1 - tip, yph_top, yph_bot, OR_HDR,  point=tip, notch=False, zorder=4)
chevron(P2x0,        P2x1 - tip, yph_top, yph_bot, GR_HDR,  point=tip, notch=True,  zorder=4)
chevron(P3x0,        P3x1 - tip, yph_top, yph_bot, GR2_HDR, point=tip, notch=True,  zorder=4)
chevron(P4x0,        P4x1,       yph_top, yph_bot, PU_HDR,  point=0,   notch=True,  zorder=4)

txt(P1cx, (yph_top+yph_bot)/2, 'FASE 1: PREPARACAO\nE ORGANIZACAO', size=8, color=WH, bold=True)
txt(P2cx, (yph_top+yph_bot)/2, 'FASE 2: PROSPECCAO', size=10, color=WH, bold=True)
txt(P3cx, (yph_top+yph_bot)/2, 'FASE 3:\nFECHAMENTO', size=8.5, color=WH, bold=True)
txt(P4cx, (yph_top+yph_bot)/2, 'FASE 4: INTEGRACAO\nE SETUP', size=8.5, color=WH, bold=True)

# ── SWIM LANE BACKGROUNDS ─────────────────────────────────────────────────────
for i in range(len(L_H)):
    bg = '#FAFAFA' if i % 2 == 0 else WH
    filled_rect(CX0, lane_bots[i], CW, L_H[i], bg)
    line(0, lane_tops[i], FW, lane_tops[i], color=SEP, lw=0.7, ls='--')
    filled_rect(0, lane_bots[i], LW, L_H[i], LG)
    filled_rect(0, lane_bots[i], 0.12, L_H[i], L_LBL_C[i], zorder=3)

line(0, TOTAL_BOT, FW, TOTAL_BOT, color=SEP, lw=0.8, ls='-')
line(0, PHASE_TOP - PHASE_H, 0, TOTAL_BOT, color=SEP, lw=0.8, ls='-')
line(FW - 0.2, PHASE_TOP - PHASE_H, FW - 0.2, TOTAL_BOT, color=SEP, lw=0.8, ls='-')

# Lane labels
for i, (name, lc) in enumerate(zip(L_NAMES, L_LBL_C)):
    ax.text(LW/2 + 0.07, lane_mids[i], name, fontsize=7, color=lc,
            fontweight='bold', ha='center', va='center', rotation=90,
            multialignment='center', zorder=6)

ax.text(0.07, lane_mids[5] - 0.4, '*SEM ACESSO\nAO HUBSPOT',
        fontsize=5, color=RD_LBL, ha='center', va='center',
        rotation=90, multialignment='center', zorder=7)

# Phase dividers
for x in [P1x1, P2x1, P3x1]:
    line(x, PHASE_TOP - PHASE_H, x, TOTAL_BOT, color='#BBBBBB', lw=0.6, ls='--')


# ── BOX DIMENSIONS ────────────────────────────────────────────────────────────
BW = 2.1   # padrao
BH = 0.72  # padrao


# ════════════════════════════════════════════════════════════════════════════════
# LANE 0 — COMERCIAL RG
# ════════════════════════════════════════════════════════════════════════════════
L0 = lane_mids[0]

# FASE 1: Head define meta
f1_cx = P1cx
rbox(f1_cx, L0, BW + 0.1, BH, fc=OR_BOX, ec=OR_HDR)
txt(f1_cx, L0 + 0.1, 'Head define meta para', size=7.2)
txt(f1_cx, L0 - 0.12, 'novos fornecedores', size=7.2)
# seta descendo para IC (lane 3)
arr(f1_cx, L0 - BH/2, f1_cx, lane_bots[2] + 0.05, color=OR_HDR, lw=0.9)

# FASE 3: diamond "Ja tem Mob Control?"
d3_cx = P3cx
d3_cy = L0
DW3, DH3 = 0.9, 0.53
diam(d3_cx, d3_cy, DW3, DH3, fc=GR_BOX, ec=GR2_HDR)
txt(d3_cx, d3_cy, 'Ja tem\nMob Control?', size=6.5)

# SIM → Fase 4
arr(d3_cx + DW3, d3_cy, P4x0 + 0.15, d3_cy)
lbl_branch(d3_cx + DW3 + 0.42, d3_cy + 0.2, 'SIM')

# FASE 4: Conecta Dados com TI
f4_bw = P4x1 - P4x0 - 0.36
rbox(P4cx, L0, f4_bw, BH, fc=PU_BOX, ec=PU_HDR)
txt(P4cx, L0 + 0.1, 'Conecta time de Dados', size=6.8)
txt(P4cx, L0 - 0.12, 'com TI da Rede', size=6.8)

# Seta de fase 4 descendo para REDE
arr(P4cx, L0 - BH/2, P4cx, lane_tops[5] + 0.08, color=BK, lw=0.9)

# NÃO da diamond: desce para OUTRAS AREAS MOB
arr(d3_cx, d3_cy - DH3, d3_cx, lane_tops[6] + 0.06, color=BK, lw=0.9)
lbl_branch(d3_cx + 0.22, d3_cy - DH3 - 0.25, 'NAO', color=BK)


# ════════════════════════════════════════════════════════════════════════════════
# LANE 1 — KEY ACCOUNT NACIONAL
# ════════════════════════════════════════════════════════════════════════════════
L1 = lane_mids[1]
# Distribuir 3 caixas ao longo de FASE2 com espacamento fixo
# FASE2 ocupa de P2x0 a P2x1 (~50% do CW)
# Dividir em 3 slots iguais

F2W = P2x1 - P2x0
slot = F2W / 3.0

k1_cx = P2x0 + slot * 0.5
k2_cx = P2x0 + slot * 1.5
k3_cx = P2x0 + slot * 2.5

# Caixa 1: Acessa Lista
rbox(k1_cx, L1, BW - 0.05, BH + 0.15, fc=GR_BOX, ec=GR_HDR)
txt(k1_cx, L1 + 0.14, 'Acessa Lista e', size=7)
txt(k1_cx, L1 - 0.04, 'trabalha nas', size=7)
txt(k1_cx, L1 - 0.22, 'oportunidades', size=7)
arr(k1_cx + (BW-0.05)/2, L1, k2_cx - (BW+0.25)/2, L1)

# Caixa 2: Faz contato (maior com metricas)
BH2 = 1.1
rbox(k2_cx, L1 + 0.1, BW + 0.25, BH2, fc=GR_BOX2, ec=GR_HDR)
txt(k2_cx, L1 + 0.48, 'Faz contato com o fornecedor', size=7)
txt(k2_cx, L1 + 0.28, 'e apresenta o projeto', size=7)
txt(k2_cx, L1 + 0.02, 'METRICAS HubSpot:', size=6, color=MG, bold=True)
txt(k2_cx, L1 - 0.18, '% Leads trabalhados  /  % Sem movimentacao', size=5.8, color=MG, italic=True)
txt(k2_cx, L1 - 0.36, '% Sucesso/Total  /  % Sucesso/Trabalhados', size=5.8, color=MG, italic=True)
arr(k2_cx + (BW+0.25)/2, L1 + 0.1, k3_cx - (BW-0.05)/2, L1 + 0.1)

# Caixa 3: Registro HubSpot
k3_cy = L1
rbox(k3_cx, k3_cy, BW - 0.05, BH, fc=GR_HS, ec=GR2_HDR)
txt(k3_cx, k3_cy + 0.1, 'Registro de', size=7)
txt(k3_cx, k3_cy - 0.12, 'negocio no HubSpot', size=7)

# Seta de Registro KAN descendo para KAR
arr(k3_cx, k3_cy - BH/2, k3_cx, lane_tops[2] + 0.06, color=BK, lw=0.9)


# ════════════════════════════════════════════════════════════════════════════════
# LANE 2 — KEY ACCOUNT REGIONAL  (mais alta: 2.8)
# ════════════════════════════════════════════════════════════════════════════════
# Dividir em 2 linhas verticalmente dentro da lane

L2_top = lane_tops[2] - 0.18
L2_bot = lane_bots[2] + 0.18
L2_mid = lane_mids[2]
L2_row1 = L2_top - 0.5    # y da linha superior de caixas
L2_row2 = L2_bot + 0.55   # y da linha inferior (negociador + registro)

F2W = P2x1 - P2x0
slot2 = F2W / 3.5

# Row1: 3 elementos em Fase 2
r1a_cx = P2x0 + F2W * 0.12   # caixa 1 (acessa lista)
r1b_cx = P2x0 + F2W * 0.38   # caixa 2 (faz contato)
r1c_cx = P2x0 + F2W * 0.65   # diamond (tem negociador?)

BHr = 1.0

# Caixa 1: Dedicado ou Compartilhado
rbox(r1a_cx, L2_row1, BW, BHr, fc=GR_BOX, ec=GR_HDR)
txt(r1a_cx, L2_row1 + 0.25, 'Dedicado ou', size=7)
txt(r1a_cx, L2_row1 + 0.05, 'compartilhado:', size=7)
txt(r1a_cx, L2_row1 - 0.15, 'acessa lista e', size=7)
txt(r1a_cx, L2_row1 - 0.35, 'trabalha oportunidades', size=6.8)
arr(r1a_cx + BW/2, L2_row1, r1b_cx - (BW + 0.2)/2, L2_row1)

# Caixa 2: Faz contato, valida, mapeia
rbox(r1b_cx, L2_row1, BW + 0.2, BHr + 0.15, fc=GR_BOX2, ec=GR_HDR)
txt(r1b_cx, L2_row1 + 0.35, 'Faz contato, valida', size=7)
txt(r1b_cx, L2_row1 + 0.15, 'aderencia e interesse;', size=7)
txt(r1b_cx, L2_row1 - 0.05, 'Mapeia oportunidades', size=7)
txt(r1b_cx, L2_row1 - 0.25, 'com a REDE', size=7)
arr(r1b_cx + (BW+0.2)/2, L2_row1, r1c_cx - 0.88, L2_row1)

# Diamond: Tem negociador da rede?
DWr, DHr = 0.85, 0.55
diam(r1c_cx, L2_row1, DWr, DHr, fc=YL_DIAM, ec=OR_HDR)
txt(r1c_cx, L2_row1, 'Tem\nnegociador\nda rede?', size=6.3)

# SIM → caixa na row2 abaixo
envia_cx = P2x0 + F2W * 0.82
envia_cy = L2_row2 + 0.3
rbox(envia_cx, envia_cy, BW + 0.25, BHr + 0.1, fc=GR_BOX, ec=GR_HDR)
txt(envia_cx, envia_cy + 0.28, 'Envia para negociador', size=7)
txt(envia_cx, envia_cy + 0.08, 'fazer negociacoes —', size=7)
txt(envia_cx, envia_cy - 0.12, 'disparo e-mail', size=7)
txt(envia_cx, envia_cy - 0.32, 'automatico (HubSpot)', size=6.8)

# Seta SIM: desce do diamond e vai p/ caixa "Envia"
arr(r1c_cx, L2_row1 - DHr, r1c_cx, envia_cy + (BHr+0.1)/2 + 0.05, color=BK, lw=0.9)
lbl_branch(r1c_cx + 0.22, L2_row1 - DHr - 0.2, 'SIM')
arr(r1c_cx + 0.05, envia_cy, envia_cx - (BW+0.25)/2, envia_cy, color=BK, lw=0.9)

# Registro KAR (row2 direita)
reg_r_cx = P2x0 + F2W * 0.95
reg_r_cy = L2_row2 + 0.3
rbox(reg_r_cx, reg_r_cy, BW - 0.2, BH + 0.05, fc=GR_HS, ec=GR2_HDR)
txt(reg_r_cx, reg_r_cy + 0.1, 'Registro de', size=7)
txt(reg_r_cx, reg_r_cy - 0.1, 'negocio HubSpot', size=7)
arr(envia_cx + (BW+0.25)/2, envia_cy, reg_r_cx - (BW-0.2)/2, reg_r_cy, color=BK)

# Seta negociador da rede SIM desce para REDE lane
arr(r1c_cx, envia_cy - (BHr+0.1)/2 - 0.05,
    r1c_cx, lane_tops[5] + 0.08, color=BK, lw=0.9)


# ════════════════════════════════════════════════════════════════════════════════
# LANE 3 — IC
# ════════════════════════════════════════════════════════════════════════════════
L3 = lane_mids[3]

# FASE 1: Atualiza lista target
ic1_cx = P1cx - 0.1
rbox(ic1_cx, L3, BW + 0.2, BH + 0.25, fc=OR_BOX, ec=OR_HDR)
txt(ic1_cx, L3 + 0.22, 'Atualiza lista Target', size=7)
txt(ic1_cx, L3 + 0.02, 'separada — Contas', size=7)
txt(ic1_cx, L3 - 0.18, 'Nacionais e Regionais', size=7)
arr(ic1_cx + (BW+0.2)/2, L3, P2x0 - 0.08, L3)

# FASE 2: Carga HubSpot (logo no inicio de FASE2)
ic2_cx = P2x0 + (P2x1 - P2x0) * 0.12
rbox(ic2_cx, L3, BW, BH + 0.2, fc=OR_HDR, ec=OR_HDR, lw=1.5)
txt(ic2_cx, L3 + 0.22, 'Carga para Funil', size=7, color=WH, bold=True)
txt(ic2_cx, L3 + 0.00, 'HubSpot — integracao', size=7, color=WH, bold=True)
txt(ic2_cx, L3 - 0.22, 'automatizada', size=7, color=WH, bold=True)

# Setas de IC para KAN e KAR
arr(ic2_cx, L3 + (BH+0.2)/2, ic2_cx, lane_bots[1] + 0.06, color=OR_HDR, lw=1.0)
# segunda seta (para KAR)
arr(ic2_cx - 0.3, L3 + (BH+0.2)/2,
    ic2_cx - 0.3, lane_bots[2] + 0.08, color=OR_HDR, lw=1.0)


# ════════════════════════════════════════════════════════════════════════════════
# LANE 4 — FORNECEDOR
# ════════════════════════════════════════════════════════════════════════════════
L4 = lane_mids[4]

forn_cx = P2x0 + (P2x1 - P2x0) * 0.40
DWf, DHf = 0.92, 0.54
diam(forn_cx, L4, DWf, DHf, fc=YL_DIAM, ec=GR2_HDR)
txt(forn_cx, L4, 'Qualificado?', size=7.2, bold=True)

# NAO → Descartado abaixo na mesma lane
disc_cy = L4 - DHf - 0.55
arr(forn_cx, L4 - DHf, forn_cx, disc_cy + BH/2)
lbl_branch(forn_cx + 0.22, L4 - DHf - 0.28, 'NAO')
rbox(forn_cx, disc_cy, BW - 0.2, BH, fc=RD_BOX, ec='#C62828')
txt(forn_cx, disc_cy, 'Descartado\nno HubSpot', size=7, color='#C62828', bold=True)

# SIM → seta p/ cima para conectar com KAR
arr(forn_cx + DWf, L4,
    forn_cx + DWf + 0.05, lane_tops[4], color=BK, lw=0.8)


# ════════════════════════════════════════════════════════════════════════════════
# LANE 5 — REDE
# ════════════════════════════════════════════════════════════════════════════════
L5 = lane_mids[5]

# FASE 2: Negociador recorrencia semanal
neg_cx = P2x0 + (P2x1 - P2x0) * 0.38
neg_bw = BW + 0.6
neg_bh = BH + 0.2
rbox(neg_cx, L5, neg_bw, neg_bh, fc=GR_BOX, ec=GR2_HDR)
txt(neg_cx, L5 + 0.1, 'Negociador: recorrencia semanal', size=7)
txt(neg_cx, L5 - 0.12, 'para retorno dos resultados', size=7)

# FASE 4: Recebe modelo de integracao
rec_bw = P4x1 - P4x0 - 0.3
rbox(P4cx, L5, rec_bw, neg_bh + 0.1, fc=PU_BOX, ec=PU_HDR)
txt(P4cx, L5 + 0.18, 'Recebe e aceita modelo', size=7)
txt(P4cx, L5 - 0.02, 'de integracao ou apresenta', size=7)
txt(P4cx, L5 - 0.22, 'modelo alternativo', size=7)


# ════════════════════════════════════════════════════════════════════════════════
# LANE 6 — OUTRAS AREAS MOB
# ════════════════════════════════════════════════════════════════════════════════
L6 = lane_mids[6]

# FASE 3: Aditivo de contrato
adi_cx = P3cx - 0.3
rbox(adi_cx, L6, BW, BH + 0.1, fc=GR_BOX, ec=GR2_HDR)
txt(adi_cx, L6 + 0.1, 'Aditivo de contrato', size=7)
txt(adi_cx, L6 - 0.12, 'para adicao de produto', size=7)
arr(adi_cx + BW/2, L6, adi_cx + BW/2 + 0.5, L6)

# Diamond: Tem integracao de dados?
DWi, DHi = 0.78, 0.5
int_cx = adi_cx + BW/2 + 0.5 + DWi
diam(int_cx, L6, DWi, DHi, fc=YL_DIAM, ec=PU_HDR)
txt(int_cx, L6, 'Tem\nint.dados?', size=6.3)

# SIM → Segue Implantacao
seg_cx = int_cx + DWi + 0.6
rbox(seg_cx, L6, BW - 0.2, BH, fc=GR_BOX, ec=GR2_HDR)
txt(seg_cx, L6 + 0.1, 'Segue para', size=7)
txt(seg_cx, L6 - 0.12, 'Implantacao', size=7, bold=True)
arr(int_cx + DWi, L6, seg_cx - (BW-0.2)/2, L6)
lbl_branch(int_cx + DWi + 0.3, L6 + 0.2, 'SIM')

# NAO → vai para REDE FASE4 (seta descendo)
arr(int_cx, L6 - DHi, int_cx, lane_bots[6] - 0.05, color=BK, lw=0.8)
lbl_branch(int_cx + 0.2, L6 - DHi - 0.2, 'NAO')

# ── FOOTER ────────────────────────────────────────────────────────────────────
filled_rect(0, 0, FW, TOTAL_BOT + 0.02, LG)
txt(FW/2, TOTAL_BOT / 2 + 0.15,
    'Mob2Con  |  RG 2.0  |  Reuniao Operacional 26/05/2026  |  Processo Comercial — Proposta Simplificada',
    size=8, color=MG)

# ── LEGENDA ───────────────────────────────────────────────────────────────────
leg_y  = TOTAL_BOT - 0.25
leg_items = [
    (OR_BOX,   'IC / Comercial'),
    (GR_BOX,   'Key Account — processo'),
    (GR_BOX2,  'Key Account — destaque'),
    (GR_HS,    'Registro HubSpot'),
    (YL_DIAM,  'Decisao'),
    (RD_BOX,   'Descarte'),
    (PU_BOX,   'Integracao / Setup'),
    (OR_HDR,   'Carga automatizada'),
]
lx = LW + 0.5
for fc, lbl_t in leg_items:
    rbox(lx, leg_y, 0.28, 0.22, fc=fc, ec=MG, lw=0.5, r=0.04, zorder=7)
    txt(lx + 0.42, leg_y, lbl_t, size=6.5, color=BK, ha='left', zorder=7)
    lx += 4.0

# ── SAVE ──────────────────────────────────────────────────────────────────────
base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
out  = os.path.join(base, 'mari2', 'fluxograma_processo_rg2.png')
plt.tight_layout(pad=0.1)
plt.savefig(out, dpi=DPI, bbox_inches='tight', facecolor=WH)
plt.close()
print(f'[OK] Salvo: {out}')
