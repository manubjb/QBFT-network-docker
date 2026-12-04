"""Animação 1 (slides da defesa): cenário A, txpool com o limite padrão.

Reconstrução visual de dados agregados; não é gravação da rede.
Desenho: painel do cenário A de claude/figuras/cenarios_ilustrado.py.

Fontes dos números (lidas com git show; nenhum arquivo de resultado é
copiado para esta branch):
- TCC, Cap. 6: 9,50 e 15,45 TPS confirmados em 10 e 20 TPS; ~73% de
  rejeição em 40 TPS (n = 2).
- latinoware2026:caliper-workspace/resultados/A-txpool-padrao/resumo.csv,
  médias de n = 2: enviadas (succ + fail) 301, 601 e 1.201; confirmadas
  (succ) 301, 601 e 324; rejeitadas (fail) 0, 0 e 877.
- latinoware2026:config/qbftConfigFile.json: blockperiodseconds = 2.
- latinoware2026:.../A-txpool-padrao/diagnostico/rep1.txt e rep2.txt:
  bloco cheio = 32 transações.

Escala visual (não é dado medido): cada quadradinho vale 8 transações, de
modo que o bloco cheio tem 4 quadradinhos, como o cubo da figura; 2 s de
rede viram 0,3 s de vídeo.

Uso: python3 anim_cenario_a.py saida.mp4   (rodar dentro do repositório)
"""
import sys
from collections import deque
from matplotlib.animation import FFMpegWriter
from matplotlib.patches import FancyBboxPatch
from matplotlib.colors import to_rgba
import comum as c
from comum import AZUL, LARANJA, ROXO, VERDE, VERMELHO, CINZA, TEXTO

RODADAS = [
    dict(taxa=10, enviadas=301, confirmadas=301, rejeitadas=0,
         resultado="9,50 TPS confirmados", cor=VERDE),
    dict(taxa=20, enviadas=601, confirmadas=601, rejeitadas=0,
         resultado="15,45 TPS confirmados", cor=VERDE),
    dict(taxa=40, enviadas=1201, confirmadas=324, rejeitadas=877,
         resultado="~73% rejeitadas", cor=VERMELHO),
]
TX_POR_QUADRADINHO = 8
BLOCO_CHEIO = 4            # quadradinhos (32 transações)
LUGARES_FILA = 4           # como na figura do cenário A

FPS = 30
TICK = 0.3                 # 2 s de rede
JANELA = 15 * TICK         # txDuration = 30 s
VOO = 0.5                  # Caliper -> entrada da txpool
VOO_REDE = 0.2             # txpool -> rede
VOO_LIXO = 0.45
INICIO, PAUSA, FINAL = 1.0, 1.3, 3.5


def conferir():
    """Confere os números acima contra o resumo.csv da tag latinoware2026."""
    r = c.ler_resumo("latinoware2026:caliper-workspace/resultados/"
                     "A-txpool-padrao/resumo.csv")
    for R in RODADAS:
        k = f"tps-{R['taxa']}"
        assert r[(k, "succ")] == R["confirmadas"], k
        assert r[(k, "fail")] == R["rejeitadas"], k
        assert r[(k, "succ")] + r[(k, "fail")] == R["enviadas"], k
    assert round(r[("tps-10", "throughput_tps")], 2) == 9.50
    assert round(r[("tps-20", "throughput_tps")], 2) == 15.45
    assert round(100 * r[("tps-40", "fail")] / 1201) == 73


def simular():
    tokens, blocos, janelas = [], {}, []
    fila, n_tick, t0 = deque(), 0, INICIO
    for ir, R in enumerate(RODADAS):
        n_env = round(R["enviadas"] / TX_POR_QUADRADINHO)
        n_conf = round(R["confirmadas"] / TX_POR_QUADRADINHO)
        novos = []
        for j in range(n_env):
            sp = t0 + (j + 0.5) * JANELA / n_env
            novos.append(dict(r=ir, spawn=sp, chegada=sp + VOO, destino=None,
                              ranks=[], saida=None))
        tokens += novos
        pend, aceitas, t_fim = deque(novos), 0, t0 + JANELA
        while pend or fila:
            t_tick = n_tick * TICK
            if pend and pend[0]["chegada"] < t_tick:
                tk = pend.popleft()
                # Sem rejeição medida, tudo entra. Com rejeição, entra só se
                # há lugar na fila e até o total confirmado medido.
                if R["rejeitadas"] == 0 or (aceitas < n_conf
                                            and len(fila) < LUGARES_FILA):
                    tk["destino"] = "fila"
                    tk["ranks"].append((tk["chegada"], len(fila)))
                    fila.append(tk)
                    aceitas += 1
                else:
                    tk["destino"] = "lixo"
                    t_fim = max(t_fim, tk["chegada"] + VOO_LIXO)
            else:
                k = min(BLOCO_CHEIO, len(fila))
                for _ in range(k):
                    tk = fila.popleft()
                    tk["saida"] = t_tick
                    t_fim = max(t_fim, t_tick + VOO_REDE)
                for i, tk in enumerate(fila):
                    tk["ranks"].append((t_tick, i))
                if k:
                    blocos[n_tick] = k
                n_tick += 1
        janelas.append((t0, t_fim))
        t0 = t_fim + PAUSA
    return tokens, blocos, janelas, janelas[-1][1] + FINAL


def bezier(p0, p1, p2, u):
    a, b = (1 - u) ** 2, 2 * (1 - u) * u
    return (a * p0[0] + b * p1[0] + u * u * p2[0],
            a * p0[1] + b * p1[1] + u * u * p2[1])


def main(saida):
    try:
        conferir()
    except FileNotFoundError:
        print("aviso: git indisponível; números não conferidos")
    tokens, blocos, janelas, total = simular()

    fig, ax = c.nova_figura()
    # ---------- fundo estático (painel A da figura aprovada) ----------
    y0, y1 = 7.5, 29.5
    yc = y0 + (y1 - y0) * 0.56
    c.painel(ax, 0.4, 99.6, y0, y1, "CENÁRIO A", "txpool com o limite padrão")
    c.remetente(ax, 6.0, yc)
    c.seta(ax, 10.0, yc, 28.6, yc)
    taxa_txt = ax.text(19.3, yc + 1.9, "", ha="center", va="bottom",
                       fontsize=9.5, color="#5a5a5a", fontweight="bold")
    xf, lugares = c.caixa_fila(ax, 29.4, LUGARES_FILA, yc,
                               "limite padrão de\ntransações por remetente")
    X_REDE, X_OK, S, PASSO = 62.0, 94.5, 4.4, 8.2
    xs = [X_REDE + i * PASSO for i in range(3)]
    yb = yc - S / 2
    for a, b in zip(xs[:-1], xs[1:]):
        ax.plot([a + S + 1.4, b], [yc, yc], color=ROXO, lw=2.2, zorder=3)
    ax.text(xs[0] - 1.0, yc + 4.3, "blocos", va="center", ha="right",
            fontsize=10.5, fontweight="bold", color=ROXO)
    c.validadores(ax, (xs[0] + xs[-1] + S) / 2, yb - 4.0)
    c.seta(ax, xf + 0.3, yc, xs[0] - 0.4, yc)
    c.seta(ax, xs[-1] + S + 1.3 + 0.2, yc, X_OK - 2.3, yc)
    ax.text(X_OK, yc - 3.0, "confirmadas", ha="center", va="top", fontsize=9.5,
            fontweight="bold", color=VERDE)
    XL = 24.5
    ax.annotate("", xy=(XL, yc - 5.6), xytext=(27.6, yc - 1.0),
                arrowprops=dict(arrowstyle="-|>", color=VERMELHO, lw=1.4,
                                mutation_scale=12,
                                connectionstyle="arc3,rad=-0.35"))
    c.lixeira(ax, XL, yc - 5.8)

    # ---------- cabeçalho: rounds e contadores ----------
    ax.text(50, 51.6, "Rounds do Caliper: taxa de envio solicitada "
            "(média de 2 repetições)", ha="center", va="center", fontsize=10,
            color="#7a7a7a")
    chips = []
    for i, R in enumerate(RODADAS):
        cx = 33 + 17 * i
        caixa = FancyBboxPatch((cx - 5, 45.6), 10, 3.2,
                               boxstyle="round,pad=0,rounding_size=1.0",
                               fc="white", ec="#c8c8c8", lw=1.2)
        ax.add_patch(caixa)
        txt = ax.text(cx, 47.2, f"{R['taxa']} TPS", ha="center", va="center",
                      fontsize=12, fontweight="bold", color="#9a9a9a")
        res = ax.text(cx, 43.4, R["resultado"], ha="center", va="center",
                      fontsize=10, fontweight="bold", color=R["cor"], alpha=0)
        chips.append((caixa, txt, res))
    cont = []
    for cx, rot, cor in [(33, "enviadas", LARANJA), (50, "confirmadas", VERDE),
                         (67, "rejeitadas", VERMELHO)]:
        n = ax.text(cx, 37.6, "", ha="center", va="center", fontsize=22,
                    fontweight="bold", color=cor)
        ax.text(cx, 34.7, rot, ha="center", va="center", fontsize=10,
                color=TEXTO)
        cont.append(n)
    c.rotulo_reconstrucao(ax, "Reconstrução visual de dados agregados do "
                          "Caliper; não é gravação da rede. Tempo comprimido "
                          "(2 s de rede = 0,3 s); cada quadradinho = 8 transações.")

    porr = [[tk for tk in tokens if tk["r"] == i] for i in range(len(RODADAS))]

    def slot(rank):
        return lugares[LUGARES_FILA - 1 - rank]

    dyn = []

    def quadro(t):
        for a in dyn:
            a.remove()
        dyn.clear()
        # rodada exibida
        ir = max([i for i, (s, _) in enumerate(janelas) if s <= t], default=None)
        for i, (caixa, txt, res) in enumerate(chips):
            ativa = ir == i and t < janelas[i][1]
            feita = t >= janelas[i][1]
            caixa.set_facecolor(to_rgba(VERMELHO, 0.12) if ativa else "white")
            caixa.set_edgecolor(VERMELHO if ativa else "#c8c8c8")
            txt.set_color(VERMELHO if ativa else (TEXTO if feita else "#9a9a9a"))
            res.set_alpha(c.ease((t - janelas[i][1]) / 0.3) if feita else 0)
        if ir is None:
            taxa_txt.set_text("")
            for n in cont:
                n.set_text("")
        else:
            R, tk_r = RODADAS[ir], porr[ir]
            taxa_txt.set_text(f"{R['taxa']} TPS")
            env = sum(tk["spawn"] <= t for tk in tk_r)
            aceit = [tk for tk in tk_r if tk["destino"] == "fila"]
            conf = sum(tk["saida"] + VOO_REDE <= t for tk in aceit)
            rej_tot = [tk for tk in tk_r if tk["destino"] == "lixo"]
            rej = sum(tk["chegada"] <= t for tk in rej_tot)
            cont[0].set_text(c.milhar(round(R["enviadas"] * env / len(tk_r))))
            cont[1].set_text(c.milhar(round(R["confirmadas"] * conf / len(aceit))))
            cont[2].set_text(c.milhar(round(R["rejeitadas"] * rej / len(rej_tot))
                                      if rej_tot else 0))
        # relógios e cadeia de blocos
        frac = (t % TICK) / TICK
        for a, b in zip(xs[:-1], xs[1:]):
            dyn.extend(c.relogio(ax, (a + S + b) / 2 + 0.6, yc + 4.3, frac=frac))
        m = int((t - VOO_REDE) // TICK)
        idade = t - (m * TICK + VOO_REDE)
        novo = blocos.get(m, 0) > 0
        for i, n in enumerate(range(m - 2, m + 1)):
            br = (1 - c.ease(idade / 0.25)) if (n == m and novo) else 0.0
            dyn.extend(c.cubo(ax, xs[i], yb, S, k=blocos.get(n, 0), brilho=br))
        dyn.extend(c.confirmadas(ax, X_OK, yc,
                                 pulso=(1 - c.ease(idade / 0.3)) if novo else 0))
        # transações
        for tk in tokens:
            if tk["spawn"] > t:
                continue
            if t < tk["chegada"]:
                x = 11.2 + (28.0 - 11.2) * (t - tk["spawn"]) / VOO
                dyn.append(c.token(ax, x, yc, LARANJA))
            elif tk["destino"] == "lixo":
                u = (t - tk["chegada"]) / VOO_LIXO
                if u < 1:
                    x, y = bezier((28.0, yc), (27.4, yc - 4.2), (XL, yc - 6.8), u)
                    al = 1.0 if u < 0.65 else 1 - (u - 0.65) / 0.35
                    dyn.append(c.token(ax, x, y, LARANJA, ang=40 * u, alpha=al))
            elif t < tk["saida"]:
                rk = tk["ranks"]
                idx = max(i for i, (ti, _) in enumerate(rk) if ti <= t)
                ti, rank = rk[idx]
                if rank >= LUGARES_FILA:
                    continue
                e = c.ease((t - ti) / 0.12)
                al = 1.0
                if idx == 0:
                    x = 28.0 + (slot(rank) - 28.0) * e
                elif rk[idx - 1][1] >= LUGARES_FILA:
                    x, al = slot(rank), e
                else:
                    x = slot(rk[idx - 1][1]) + (slot(rank) - slot(rk[idx - 1][1])) * e
                if al > 0:
                    dyn.append(c.token(ax, x, yc, LARANJA, alpha=al))
            elif t < tk["saida"] + VOO_REDE:
                rank = [r for ti, r in tk["ranks"] if ti < tk["saida"]][-1]
                u = (t - tk["saida"]) / VOO_REDE
                x0 = slot(rank)
                al = 1.0 if u < 0.7 else 1 - (u - 0.7) / 0.3
                dyn.append(c.token(ax, x0 + (xs[0] - 0.4 - x0) * u, yc, LARANJA,
                                   alpha=al))

    w = FFMpegWriter(fps=FPS, codec="libx264", bitrate=-1,
                     extra_args=["-preset", "veryfast", "-crf", "18",
                                 "-pix_fmt", "yuv420p"])
    with w.saving(fig, saida, dpi=c.DPI):
        for f in range(int(total * FPS)):
            quadro(f / FPS)
            w.grab_frame(facecolor="white")
    print(f"{saida}: {total:.1f} s; rounds {[(round(a, 1), round(b, 1)) for a, b in janelas]}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "cenario_a.mp4")
