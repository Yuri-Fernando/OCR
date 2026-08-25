"""
Organograma RG 2.0 — Mob2Con
HEAD RG 2.0 → Comercial | IC | Operacional com gaps sinalizados
Saída: mari2/organograma_rg2.png
"""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import os

# ── PALETA ────────────────────────────────────────────────────────────────────
OR   = '#E87228'   # laranja Mob2Con
GR   = '#2E7D32'   # verde escuro
BL   = '#1B3A6B'   # azul escuro
PU   = '#7B3FA0'   # roxo IC
YL   = '#F9E79F'   # amarelo gap warning
RD   = '#C62828'   # vermelho gap crítico
RD_L = '#FFCCCC'   # vermelho claro bg
YL_L = '#FFF9E6'   # amarelo claro bg
GR_L = '#E8F5E9'   # verde claro bg
BL_L = '#E3EAF6'   # azul claro bg
PU_L = '#F3EAF9'   # roxo claro bg
OR_L = '#FEF0E6'   # laranja claro bg
WH   = '#FFFFFF'
BK   = '#1A1A1A'
MG   = '#555555'
LG   = '#F4F4F4'
SL   = '#CCCCCC'

DPI = 180
FW, FH = 26, 18
fig, ax = plt.subplots(figsize=(FW, FH), dpi=DPI)
ax.set_xlim(0, FW)
ax.set_ylim(0, FH)
ax.set_aspect('equal')
ax.axis('off')
fig.patch.set_facecolor('#FAFAFA')
ax.set_facecolor('#FAFAFA')


# ── HELPERS ───────────────────────────────────────────────────────────────────
def box(cx, cy, w, h, fc=WH, ec=MG, lw=1.2, r=0.18, zorder=3, bold_border=False):
    bx, by = cx - w/2, cy - h/2
    elw = 2.2 if bold_border else lw
    p = FancyBboxPatch((bx, by), w, h,
                       boxstyle=f'round,pad=0.04,rounding_size={r}',
                       facecolor=fc, edgecolor=ec, linewidth=elw, zorder=zorder)
    ax.add_patch(p)

def lbl(cx, cy, text, size=9, color=BK, bold=False, italic=False, zorder=6):
    ax.text(cx, cy, text,
            fontsize=size, color=color,
            fontweight='bold' if bold else 'normal',
            fontstyle='italic' if italic else 'normal',
            ha='center', va='center',
            multialignment='center', zorder=zorder)

def conn(x1, y1, x2, y2, color=MG, lw=1.5, style='-'):
    ax.plot([x1, x2], [y1, y2], color=color, lw=lw, linestyle=style,
            solid_capstyle='round', zorder=2)

def badge(cx, cy, text, bg=RD_L, fg=RD, size=6.5):
    bw, bh = len(text) * 0.115 + 0.3, 0.28
    p = FancyBboxPatch((cx - bw/2, cy - bh/2), bw, bh,
                       boxstyle='round,pad=0.02,rounding_size=0.06',
                       facecolor=bg, edgecolor=fg, linewidth=0.8, zorder=7)
    ax.add_patch(p)
    ax.text(cx, cy, text, fontsize=size, color=fg, fontweight='bold',
            ha='center', va='center', zorder=8)


# ── TÍTULO ────────────────────────────────────────────────────────────────────
ax.add_patch(FancyBboxPatch((0.3, FH-1.3), FW-0.6, 1.1,
             boxstyle='round,pad=0.05,rounding_size=0.12',
             facecolor=BL, edgecolor='none', zorder=2))
lbl(FW/2, FH-0.75, 'ORGANOGRAMA  RG 2.0  —  MOB2CON',
    size=17, color=WH, bold=True)

# Subtítulo
lbl(FW/2, FH-1.7, 'Estrutura de Papéis · Responsabilidades · Gaps Identificados',
    size=10, color=MG, italic=True)


# ── NÍVEL 0 — HEAD RG 2.0 ─────────────────────────────────────────────────────
HX, HY = FW/2, FH - 3.2
HW, HH = 4.2, 0.95
box(HX, HY, HW, HH, fc=OR, ec='#B85510', lw=2.5, r=0.22, bold_border=True)
lbl(HX, HY + 0.08, 'HEAD  RG 2.0', size=14, color=WH, bold=True)
lbl(HX, HY - 0.28, 'Gestão geral · Reunião Dir. Comercial das redes', size=7.5, color='#FFE0CC')

# Linha trunk do HEAD para os 3 pilares
trunk_y = HY - HH/2 - 0.05
conn(HX, trunk_y, HX, trunk_y - 0.55, color=OR, lw=2.2)
horiz_y = trunk_y - 0.55

# Posições dos 3 pilares
COL = {'COM': FW*0.18, 'IC': FW/2, 'OP': FW*0.82}
PILAR_Y = horiz_y - 0.0

# Linha horizontal conectando os 3
conn(COL['COM'], horiz_y, COL['OP'], horiz_y, color=SL, lw=1.8)

# ── PILARES (Nível 1) ─────────────────────────────────────────────────────────
PW, PH = 4.4, 0.85

# COMERCIAL
box(COL['COM'], PILAR_Y, PW, PH, fc=OR, ec='#B85510', lw=2, r=0.18)
lbl(COL['COM'], PILAR_Y + 0.1, 'COMERCIAL', size=12, color=WH, bold=True)
lbl(COL['COM'], PILAR_Y - 0.22, 'Prospecção · Relacionamento · Fechamento', size=7, color='#FFE0CC')
conn(COL['COM'], horiz_y, COL['COM'], PILAR_Y + PH/2, color=OR, lw=1.8)

# IC
box(COL['IC'], PILAR_Y, PW, PH, fc=PU, ec='#5A1A80', lw=2, r=0.18)
lbl(COL['IC'], PILAR_Y + 0.1, 'INTELIGÊNCIA COMERCIAL', size=10, color=WH, bold=True)
lbl(COL['IC'], PILAR_Y - 0.22, 'IC — Dados · BI · Lista Target · HubSpot', size=7, color='#E8D0F5')
conn(COL['IC'], horiz_y, COL['IC'], PILAR_Y + PH/2, color=PU, lw=1.8)

# OPERACIONAL
box(COL['OP'], PILAR_Y, PW, PH, fc=GR, ec='#1B5E20', lw=2, r=0.18)
lbl(COL['OP'], PILAR_Y + 0.1, 'OPERACIONAL', size=12, color=WH, bold=True)
lbl(COL['OP'], PILAR_Y - 0.22, 'Execução · Monitoramento · Reports', size=7, color='#C8E6C9')
conn(COL['OP'], horiz_y, COL['OP'], PILAR_Y + PH/2, color=GR, lw=1.8)


# ── COMERCIAL — sub-papéis (Nível 2) ──────────────────────────────────────────
com_sub_y = PILAR_Y - PH/2 - 0.55
com_trunk_y = PILAR_Y - PH/2 - 0.02
conn(COL['COM'], com_trunk_y, COL['COM'], com_trunk_y - 0.53, color=OR, lw=1.5)
com_hz_y = com_trunk_y - 0.53

# 2 sub-colunas
C_NAC = COL['COM'] - 1.4
C_REG = COL['COM'] + 1.4
conn(C_NAC, com_hz_y, C_REG, com_hz_y, color=SL, lw=1.2)

# Nacional
NW, NH = 2.55, 1.0
box(C_NAC, com_sub_y, NW, NH, fc=OR_L, ec=OR, lw=1.5, r=0.14)
lbl(C_NAC, com_sub_y + 0.22, 'GESTOR DE\nGRANDES CONTAS', size=8.5, color=OR, bold=True)
lbl(C_NAC, com_sub_y - 0.18, 'Nacional  ·  Dono do número\n80% faturamento (Pareto)', size=7, color=MG)
conn(C_NAC, com_hz_y, C_NAC, com_sub_y + NH/2, color=OR, lw=1.2)

# Regional
box(C_REG, com_sub_y, NW + 0.2, NH + 0.15, fc=OR_L, ec=OR, lw=1.5, r=0.14)
lbl(C_REG, com_sub_y + 0.30, 'KEY ACCOUNT\nREGIONAL', size=8.5, color=OR, bold=True)
lbl(C_REG, com_sub_y - 0.12, 'Dedicado ou Compartilhado\nAcesso ao HubSpot [OK]', size=7, color=MG)
conn(C_REG, com_hz_y, C_REG, com_sub_y + (NH+0.15)/2, color=OR, lw=1.2)

# Sub-sub: Dedicado / Compartilhado
reg_sub_y = com_sub_y - (NH+0.15)/2 - 0.5
reg_trunk_y = com_sub_y - (NH+0.15)/2 - 0.02
conn(C_REG, reg_trunk_y, C_REG, reg_trunk_y - 0.48, color=OR, lw=1.1)
reg_hz_y = reg_trunk_y - 0.48

C_DED = C_REG - 1.15
C_COM = C_REG + 1.15
conn(C_DED, reg_hz_y, C_COM, reg_hz_y, color=SL, lw=0.9)

SW, SH = 1.95, 0.72
box(C_DED, reg_sub_y, SW, SH, fc=WH, ec=OR, lw=1.0, r=0.12)
lbl(C_DED, reg_sub_y + 0.1, 'Dedicado', size=8, color=OR, bold=True)
lbl(C_DED, reg_sub_y - 0.15, 'Grandes carteiras\n(ex: WBS, BRF)', size=6.5, color=MG)
conn(C_DED, reg_hz_y, C_DED, reg_sub_y + SH/2, color=OR, lw=0.9)

box(C_COM, reg_sub_y, SW, SH, fc=WH, ec=OR, lw=1.0, r=0.12)
lbl(C_COM, reg_sub_y + 0.1, 'Compartilhado', size=8, color=OR, bold=True)
lbl(C_COM, reg_sub_y - 0.15, 'Múltiplas redes\ncarteiras menores', size=6.5, color=MG)
conn(C_COM, reg_hz_y, C_COM, reg_sub_y + SH/2, color=OR, lw=0.9)


# ── IC — sub-papel (Nível 2) ───────────────────────────────────────────────────
ic_sub_y = PILAR_Y - PH/2 - 0.55
conn(COL['IC'], PILAR_Y - PH/2, COL['IC'], ic_sub_y + 0.62, color=PU, lw=1.5)

IW, IH = 3.8, 1.1
box(COL['IC'], ic_sub_y + 0.12, IW, IH, fc=PU_L, ec=PU, lw=1.5, r=0.14)
lbl(COL['IC'], ic_sub_y + 0.55, 'COORDENADOR IBI', size=9.5, color=PU, bold=True)
lbl(COL['IC'], ic_sub_y + 0.28, 'Mariliana', size=8, color=PU, italic=True)
lbl(COL['IC'], ic_sub_y - 0.10, 'Gera Lista Target  ·  Controla BI Comercial\nCarga HubSpot (automatizada)', size=7, color=MG)

# Gap badge IBI
badge(COL['IC'], ic_sub_y - 0.52,
      '[VAGO]  Alocacao Nacional x Regional sem responsavel',
      bg=YL_L, fg='#B8860B', size=6.8)

# Segunda linha IC — gap rituais
gap_ic_y = ic_sub_y - 0.95
box(COL['IC'], gap_ic_y, IW, 0.58, fc=RD_L, ec=RD, lw=1.2, r=0.12)
lbl(COL['IC'], gap_ic_y + 0.10, '[A CRIAR]  Rituais de negociacao + KPIs', size=7.5, color=RD, bold=True)
lbl(COL['IC'], gap_ic_y - 0.15, 'Semanal (relacionamento)  ·  Mensal (fechamento)  — nao existem', size=6.5, color=RD)
conn(COL['IC'], ic_sub_y + 0.12 - IH/2, COL['IC'], gap_ic_y + 0.58/2, color=PU, lw=1.0)


# ── OPERACIONAL — 3 sub-módulos (Nível 2) ─────────────────────────────────────
op_sub_y = PILAR_Y - PH/2 - 0.55
op_trunk_y = PILAR_Y - PH/2 - 0.02
conn(COL['OP'], op_trunk_y, COL['OP'], op_trunk_y - 0.53, color=GR, lw=1.5)
op_hz_y = op_trunk_y - 0.53

O_GP  = COL['OP'] - 2.05
O_SIS = COL['OP']
O_REP = COL['OP'] + 2.05
conn(O_GP, op_hz_y, O_REP, op_hz_y, color=SL, lw=1.2)

OW, OH = 3.5, 1.1

# Gestão de Promotores
box(O_GP, op_sub_y + 0.12, OW, OH, fc=GR_L, ec=GR, lw=1.5, r=0.14)
lbl(O_GP, op_sub_y + 0.58, 'GESTÃO DE\nPROMOTORES', size=9, color=GR, bold=True)
lbl(O_GP, op_sub_y - 0.12, 'Monitora horas entregues vs. vendidas\nTreina MobConnect · Abatimentos agência', size=7, color=MG)
conn(O_GP, op_hz_y, O_GP, op_sub_y + OH/2 + 0.12, color=GR, lw=1.2)

# Sistemática
box(O_SIS, op_sub_y + 0.12, OW, OH, fc=GR_L, ec=GR, lw=1.5, r=0.14)
lbl(O_SIS, op_sub_y + 0.58, 'SISTEMÁTICA', size=9.5, color=GR, bold=True)
lbl(O_SIS, op_sub_y + 0.18, 'Verba ÷ R$45 = Horas disponíveis', size=7.5, color=BK)
lbl(O_SIS, op_sub_y - 0.15, 'Setup inicial  ·  Ajustes especiais\n[GAP] Calculo ainda em planilha manual', size=7, color=MG)
conn(O_SIS, op_hz_y, O_SIS, op_sub_y + OH/2 + 0.12, color=GR, lw=1.2)

# Reports
box(O_REP, op_sub_y + 0.12, OW, OH, fc=GR_L, ec=GR, lw=1.5, r=0.14)
lbl(O_REP, op_sub_y + 0.58, 'REPORTS', size=9.5, color=GR, bold=True)
lbl(O_REP, op_sub_y + 0.15, 'Prestação de Contas (Rede + Fornecedor)', size=7, color=BK)
lbl(O_REP, op_sub_y - 0.12, 'Financeiro: 4 apurações mensais\nCentral de Análise (Radar/Piloto)', size=7, color=MG)
conn(O_REP, op_hz_y, O_REP, op_sub_y + OH/2 + 0.12, color=GR, lw=1.2)

# Sub-níveis Operacional
op_sub2_y = op_sub_y - OH/2 - 0.08

# Gestão Promotores → 2 funções
gp_trunk = op_sub_y - OH/2 - 0.08 + 0.12
conn(O_GP, op_sub_y + 0.12 - OH/2, O_GP, gp_trunk - 0.5, color=GR, lw=1.0)
gp_hz = gp_trunk - 0.5
GP1 = O_GP - 1.0
GP2 = O_GP + 1.0
conn(GP1, gp_hz, GP2, gp_hz, color=SL, lw=0.8)
GS = 1.8; GH2 = 0.68
for cx, t1, t2 in [(GP1,'Treina\nMobConnect','Promotores'), (GP2,'Monitora\nHoras/Abatimentos','Controle campo')]:
    box(cx, gp_hz - GH2/2 - 0.34, GS, GH2, fc=WH, ec=GR, lw=0.9, r=0.11)
    lbl(cx, gp_hz - GH2/2 - 0.34 + GH2*0.3, t1, size=7.5, color=GR, bold=True)
    lbl(cx, gp_hz - GH2/2 - 0.34 - GH2*0.15, t2, size=6.5, color=MG)
    conn(cx, gp_hz, cx, gp_hz - 0.34 + GH2/2 + GH2*0.15, color=GR, lw=0.8)

# Reports → Central de Análise (gap crítico)
rep_trunk = op_sub_y + 0.12 - OH/2
rep_ca_y = rep_trunk - 0.72
conn(O_REP, rep_trunk, O_REP, rep_ca_y + 0.58/2, color=GR, lw=1.0)
box(O_REP, rep_ca_y, 3.5, 0.72, fc=RD_L, ec=RD, lw=1.5, r=0.12)
lbl(O_REP, rep_ca_y + 0.18, '[A CONTRATAR]  CENTRAL DE ANALISE', size=8.5, color=RD, bold=True)
lbl(O_REP, rep_ca_y - 0.10, 'Radar / Piloto  —  CARGO A CONTRATAR\nPre-req: dashboard de indicadores pronto', size=7, color=RD)


# ── LEGENDA ───────────────────────────────────────────────────────────────────
leg_y = 0.85
leg_x = 0.6
leg_items = [
    (OR,   WH,    'Comercial / Liderança'),
    (PU,   WH,    'Inteligência Comercial'),
    (GR,   WH,    'Operacional'),
    (YL_L, '#B8860B', '[VAGO]  Gap / Papel Vago'),
    (RD_L, RD,    '[A CRIAR]  Critico / A Contratar'),
]
for fc2, fg2, txt2 in leg_items:
    p = FancyBboxPatch((leg_x, leg_y - 0.13), 0.55, 0.28,
                       boxstyle='round,pad=0.02,rounding_size=0.05',
                       facecolor=fc2, edgecolor=fg2, linewidth=0.8, zorder=6)
    ax.add_patch(p)
    ax.text(leg_x + 0.7, leg_y, txt2, fontsize=7.5, color=BK,
            va='center', zorder=7)
    leg_x += 4.6

# footer
ax.text(FW/2, 0.28,
        'Mob2Con  |  RG 2.0  |  Reunião Operacional 26/05/2026  |  Organograma de Papéis e Responsabilidades',
        fontsize=7, color=MG, ha='center', va='center')

# ── SALVAR ────────────────────────────────────────────────────────────────────
base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
out  = os.path.join(base, 'mari2', 'organograma_rg2.png')
plt.tight_layout(pad=0.15)
plt.savefig(out, dpi=DPI, bbox_inches='tight', facecolor='#FAFAFA')
plt.close()
print(f'[OK] Salvo: {out}')
