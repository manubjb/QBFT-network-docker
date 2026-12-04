"""Elementos visuais comuns às animações dos slides da defesa.

Os desenhos repetem os das figuras aprovadas do TCC (claude/figuras/
cenarios_ilustrado.py e teto.py): mesma paleta, mesmas formas e mesmas
proporções. Aqui eles só ganham parâmetros de posição e de opacidade para
poderem ser redesenhados quadro a quadro.
"""
import subprocess
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.transforms as mt
from matplotlib.patches import FancyBboxPatch, Circle, Wedge, Polygon
from matplotlib.colors import to_rgba

AZUL, LARANJA, ROXO = "#1f5fa6", "#c0661a", "#6a2c91"
VERDE, VERMELHO, CINZA = "#2e7d32", "#b3261e", "#8a8a8a"
TEXTO = "#2b2b2b"

plt.rcParams.update({"font.family": "Inter", "text.color": TEXTO})

T = 1.3            # lado do quadradinho (transação), como nas figuras
LARGURA_PX = 1920  # vídeo 1920 x 1080
FIG_W = 13.0       # mesma largura das figuras, para manter o tamanho das fontes
FIG_H = FIG_W * 9 / 16
DPI = LARGURA_PX / FIG_W
Y_MAX = 100 * 9 / 16  # eixo x de 0 a 100, proporção 16:9


def nova_figura():
    fig = plt.figure(figsize=(FIG_W, FIG_H), dpi=DPI, facecolor="white")
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 100)
    ax.set_ylim(0, Y_MAX)
    ax.set_aspect("equal")
    ax.axis("off")
    return fig, ax


def token(ax, x, y, cor, ang=0.0, alpha=1.0, t=T, z=6):
    p = FancyBboxPatch((x - t / 2, y - t / 2), t, t,
                       boxstyle=f"round,pad=0,rounding_size={t * 0.2}",
                       fc=to_rgba(cor, 0.85 * alpha), ec=to_rgba(cor, alpha),
                       lw=0.8, zorder=z)
    if ang:
        p.set_transform(mt.Affine2D().rotate_deg_around(x, y, ang) + ax.transData)
    ax.add_patch(p)
    return p


def painel(ax, x0, x1, y0, y1, titulo, sub):
    ax.add_patch(FancyBboxPatch((x0, y0), x1 - x0, y1 - y0,
                                boxstyle="round,pad=0,rounding_size=1.0",
                                fc="#f7f7f7", ec="#d0d0d0", lw=1.1))
    t = ax.text(x0 + 1.4, y1 - 1.7, titulo, fontsize=12, fontweight="bold",
                color="#4a4a4a", va="center")
    ax.annotate("  " + sub, xycoords=t, xy=(1, 0.5), va="center",
                fontsize=10.5, color="#7a7a7a", style="italic")


def remetente(ax, x, yc):
    ax.add_patch(Circle((x, yc + 2.0), 1.25, fc=to_rgba(AZUL, 0.18), ec=AZUL,
                        lw=1.6, zorder=5))
    ax.add_patch(Wedge((x, yc - 1.6), 2.3, 0, 180, fc=to_rgba(AZUL, 0.18),
                       ec=AZUL, lw=1.6, zorder=5))
    ax.text(x, yc - 3.2, "Caliper", ha="center", va="center", fontsize=10.5,
            fontweight="bold", color=AZUL)
    ax.text(x, yc - 4.8, "1 conta remetente", ha="center", va="center",
            fontsize=9, color=TEXTO)


def seta(ax, x0, y0, x1, y1, cor=CINZA, z=3):
    ax.annotate("", xy=(x1, y1), xytext=(x0, y0),
                arrowprops=dict(arrowstyle="-|>", color=cor, lw=1.4,
                                mutation_scale=13, shrinkA=0, shrinkB=0),
                zorder=z)


def caixa_fila(ax, x0, n, yc, rotulo):
    """Contorno da txpool com n lugares (sem as transações, que se movem)."""
    gap = 0.45
    w = n * T + (n + 1) * gap
    ax.add_patch(FancyBboxPatch((x0, yc - 1.4), w, 2.8,
                                boxstyle="round,pad=0,rounding_size=0.6",
                                fc=to_rgba(LARANJA, 0.10), ec=LARANJA, lw=1.8,
                                zorder=4))
    ax.text(x0 + w / 2, yc + 2.4, "txpool", ha="center", va="bottom",
            fontsize=10.5, fontweight="bold", color=LARANJA)
    ax.text(x0 + w / 2, yc - 2.5, rotulo, ha="center", va="top",
            fontsize=9, color=TEXTO, linespacing=1.3)
    lugares = [x0 + gap + T / 2 + i * (T + gap) for i in range(n)]
    return x0 + w, lugares


def lixeira(ax, x, ytopo, h=4.0, wt=4.6, wb=3.6):
    ax.add_patch(Polygon([(x - wt / 2, ytopo), (x + wt / 2, ytopo),
                          (x + wb / 2, ytopo - h), (x - wb / 2, ytopo - h)],
                         closed=True, fc=to_rgba(VERMELHO, 0.10), ec=VERMELHO,
                         lw=1.7, zorder=4))
    ax.plot([x - wt / 2 - 0.4, x + wt / 2 + 0.4], [ytopo, ytopo],
            color=VERMELHO, lw=2.4, solid_capstyle="round", zorder=7)
    token(ax, x - 0.8, ytopo - h + 1.0, CINZA, ang=15, z=5)
    token(ax, x + 0.7, ytopo - h + 1.1, CINZA, ang=-20, z=5)
    ax.text(x, ytopo - h - 0.8, "rejeitadas", ha="center", va="top",
            fontsize=9.5, fontweight="bold", color=VERMELHO)


def cubo(ax, x, y, s, k=4, d=1.3, brilho=0.0):
    """Bloco em perspectiva com k quadradinhos (0 a 4) na face frontal.

    Cada quadradinho verde vale 8 transações: o bloco cheio (4) tem 32.
    brilho (0 a 1) realça a face frontal quando o bloco acaba de ser selado.
    """
    arts = []
    arts.append(ax.add_patch(Polygon(
        [(x, y + s), (x + d, y + s + d), (x + s + d, y + s + d), (x + s, y + s)],
        closed=True, fc=to_rgba(ROXO, 0.28), ec=ROXO, lw=1.3, zorder=4)))
    arts.append(ax.add_patch(Polygon(
        [(x + s, y), (x + s + d, y + d), (x + s + d, y + s + d), (x + s, y + s)],
        closed=True, fc=to_rgba(ROXO, 0.40), ec=ROXO, lw=1.3, zorder=4)))
    arts.append(ax.add_patch(Polygon(
        [(x, y), (x + s, y), (x + s, y + s), (x, y + s)], closed=True,
        fc=to_rgba(ROXO, 0.12 + 0.25 * brilho), ec=ROXO, lw=1.5 + brilho,
        zorder=5)))
    m = 0.9
    ordem = [(0, 0), (1, 0), (0, 1), (1, 1)]
    for i, j in ordem[:k]:
        arts.append(ax.add_patch(FancyBboxPatch(
            (x + 0.75 + i * (m + 0.8), y + 0.75 + j * (m + 0.8)), m, m,
            boxstyle="round,pad=0,rounding_size=0.18",
            fc=to_rgba(VERDE, 0.85), ec=VERDE, lw=0.6, zorder=6)))
    return arts


def relogio(ax, x, y, r=1.05, frac=0.0, rotulo=True):
    """Relógio de 2 s; frac (0 a 1) é a posição do ponteiro longo no ciclo."""
    import math
    arts = [ax.add_patch(Circle((x, y), r, fc="white", ec="#5a5a5a", lw=1.3,
                                zorder=6))]
    a = math.pi / 2 - 2 * math.pi * frac
    arts += ax.plot([x, x + r * 0.65 * math.cos(a)], [y, y + r * 0.65 * math.sin(a)],
                    color="#5a5a5a", lw=1.2, zorder=7)
    arts += ax.plot([x, x + r * 0.5], [y, y], color="#5a5a5a", lw=1.2, zorder=7)
    if rotulo:
        arts.append(ax.text(x + r + 0.4, y, "2 s", va="center", fontsize=9,
                            color="#5a5a5a", fontweight="bold"))
    return arts


def validadores(ax, cx, vy):
    pos = [(cx - 2.3, vy + 1.3), (cx + 2.3, vy + 1.3),
           (cx - 2.3, vy - 1.3), (cx + 2.3, vy - 1.3)]
    for i in range(4):
        for j in range(i + 1, 4):
            ax.plot([pos[i][0], pos[j][0]], [pos[i][1], pos[j][1]],
                    color=to_rgba(ROXO, 0.45), lw=1.1, zorder=3)
    for p in pos:
        ax.add_patch(Circle(p, 0.8, fc=to_rgba(ROXO, 0.85), ec=ROXO, zorder=5))
    ax.text(cx + 3.8, vy, "4 validadores\nQBFT", ha="left", va="center",
            fontsize=9, color=TEXTO)


def confirmadas(ax, x, yc, pulso=0.0):
    arts = [ax.add_patch(Circle((x, yc), 2.0 + 0.25 * pulso,
                                fc=to_rgba(VERDE, 0.15 + 0.30 * pulso),
                                ec=VERDE, lw=1.8, zorder=5))]
    arts += ax.plot([x - 0.9, x - 0.2, x + 1.0], [yc, yc - 0.8, yc + 0.8],
                    color=VERDE, lw=2.6, solid_capstyle="round", zorder=6)
    return arts


def rotulo_reconstrucao(ax, texto):
    ax.text(1.0, 1.2, texto, ha="left", va="bottom", fontsize=8.5,
            color="#9a9a9a", style="italic")


def milhar(n):
    return f"{n:,}".replace(",", ".")


def git_show(ref_caminho):
    """Lê um arquivo de outra tag/branch sem copiá-lo para esta branch."""
    return subprocess.run(["git", "show", ref_caminho], capture_output=True,
                          text=True, check=True).stdout


def ler_resumo(ref_caminho):
    """resumo.csv do Caliper -> {(round, métrica): média}."""
    import csv
    import io
    linhas = csv.DictReader(io.StringIO(git_show(ref_caminho)))
    return {(l["round"], l["metrica"]): float(l["media"]) for l in linhas
            if not l["detalhe"]}


def ease(e):
    e = min(max(e, 0.0), 1.0)
    return e * e * (3 - 2 * e)
