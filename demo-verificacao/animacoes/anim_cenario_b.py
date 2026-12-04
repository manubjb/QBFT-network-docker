"""Animação 2 (slides da defesa): cenário B, txpool ampliada.

Reconstrução visual de dados agregados; não é gravação da rede.
Desenho: painel do cenário B de claude/figuras/cenarios_ilustrado.py.

Fontes dos números (lidas com git show; nenhum arquivo de resultado é
copiado para esta branch):
- TCC, Cap. 6 (n = 3): throughput de 9,50; 15,45; 16,02; 15,95 e 15,63 TPS
  e latência média de 1,24; 4,84; 22,66; 41,26 e 51,19 s.
- tcc2026-cenario-b:caliper-workspace/resultados/B-txpool-ajustado/
  resumo.csv: enviadas (succ + fail) 301, 601, 1.201, 1.801 e 2.401;
  confirmadas (succ) 301, 601, 1.201, 1.801 e 2.048. Em 80 TPS, as 353
  restantes não foram rejeitadas: o Caliper parou de esperar por elas.
  Por decisão da autora, elas aparecem como transações ainda na fila.
- tcc2026-cenario-b:config/qbftConfigFile.json: blockperiodseconds = 2.
- latinoware2026:.../A-txpool-padrao/diagnostico/rep1.txt e rep2.txt:
  bloco cheio = 32 transações.

"na fila" = enviadas - confirmadas no mesmo instante da reconstrução; ao fim
de cada round, vale 0, 0, 0, 0 e 353 (2.401 - 2.048).

Escala visual (não é dado medido): cada quadradinho vale 8 transações;
2 s de rede viram 0,15 s de vídeo.

Uso: python3 anim_cenario_b.py saida.mp4   (rodar dentro do repositório)
"""
import sys
from collections import deque
from matplotlib.animation import FFMpegWriter
from matplotlib.patches import FancyBboxPatch
from matplotlib.colors import to_rgba
import comum as c
from comum import AZUL, LARANJA, ROXO, VERDE, TEXTO

RODADAS = [
    dict(taxa=10, enviadas=301, confirmadas=301, tps="9,50", lat="1,24"),
    dict(taxa=20, enviadas=601, confirmadas=601, tps="15,45", lat="4,84"),
    dict(taxa=40, enviadas=1201, confirmadas=1201, tps="16,02", lat="22,66"),
    dict(taxa=60, enviadas=1801, confirmadas=1801, tps="15,95", lat="41,26"),
    dict(taxa=80, enviadas=2401, confirmadas=2048, tps="15,63", lat="51,19"),
]
TX_POR_QUADRADINHO = 8
BLOCO_CHEIO = 4            # quadradinhos (32 transações)
LUGARES_FILA = 12          # como na figura do cenário B

FPS = 30
TICK = 0.15                # 2 s de rede
JANELA = 15 * TICK         # txDuration = 30 s
VOO = 0.3
VOO_REDE = 0.12
INICIO, PAUSA, FINAL = 1.0, 1.0, 3.5


def conferir():
    """Confere os números acima contra o resumo.csv da tag tcc2026-cenario-b."""
    r = c.ler_resumo("tcc2026-cenario-b:caliper-workspace/resultados/"
                     "B-txpool-ajustado/resumo.csv")
    for R in RODADAS:
        k = f"tps-{R['taxa']}"
        assert r[(k, "succ")] == R["confirmadas"], k
        assert r[(k, "succ")] + r[(k, "fail")] == R["enviadas"], k
        tps = f"{r[(k, 'capacidade_estimada_tps')]:.2f}".replace(".", ",")
        lat = f"{r[(k, 'avg_latency_s')]:.2f}".replace(".", ",")
        assert (tps, lat) == (R["tps"], R["lat"]), (k, tps, lat)


def simular():
    tokens, blocos, janelas = [], {}, []
    fila, n_tick, t0 = deque(), 0, INICIO
    for ir, R in enumerate(RODADAS):
        n_env = round(R["enviadas"] / TX_POR_QUADRADINHO)
        n_conf = round(R["confirmadas"] / TX_POR_QUADRADINHO)
        novos = []
        for j in range(n_env):
            sp = t0 + (j + 0.5) * JANELA / n_env
            novos.append(dict(r=ir, spawn=sp, chegada=sp + VOO, ranks=[],
                              saida=None))
        tokens += novos
        pend, conf, t_fim = deque(novos), 0, t0 + JANELA
        while conf < n_conf:
            t_tick = n_tick * TICK
            if pend and pend[0]["chegada"] < t_tick:
                tk = pend.popleft()   # nada é rejeitado: tudo entra na fila
                tk["ranks"].append((tk["chegada"], len(fila)))
                fila.append(tk)
            else:
                k = min(BLOCO_CHEIO, len(fila), n_conf - conf)
                for _ in range(k):
                    tk = fila.popleft()
                    tk["saida"] = t_tick
                    t_fim = t_tick + VOO_REDE
                conf += k
                for i, tk in enumerate(fila):
                    tk["ranks"].append((t_tick, i))
                if k:
                    blocos[n_tick] = k
                n_tick += 1
        # Em 80 TPS o round termina com transações ainda na fila.
        while pend:
            tk = pend.popleft()
            tk["ranks"].append((tk["chegada"], len(fila)))
            fila.append(tk)
        janelas.append((t0, t_fim))
        t0 = t_fim + PAUSA
    congela = janelas[-1][1]
    return tokens, blocos, janelas, congela, congela + FINAL


def main(saida):
    try:
        conferir()
    except FileNotFoundError:
        print("aviso: git indisponível; números não conferidos")
    tokens, blocos, janelas, congela, total = simular()

    fig, ax = c.nova_figura()
    # ---------- fundo estático (painel B da figura aprovada) ----------
    y0, y1 = 7.5, 29.5
    yc = y0 + (y1 - y0) * 0.56
    c.painel(ax, 0.4, 99.6, y0, y1, "CENÁRIO B", "txpool ampliada")
    c.remetente(ax, 6.0, yc)
    c.seta(ax, 10.0, yc, 28.6, yc)
    taxa_txt = ax.text(19.3, yc + 1.9, "", ha="center", va="bottom",
                       fontsize=9.5, color="#5a5a5a", fontweight="bold")
    xf, lugares = c.caixa_fila(ax, 29.4, LUGARES_FILA, yc,
                               "limite ampliado para 10.000:\n"
                               "o excedente aguarda na fila")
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

    # ---------- cabeçalho: rounds, resultados e contadores ----------
    ax.text(50, 51.6, "Rounds do Caliper: taxa de envio solicitada "
            "(média de 3 repetições)", ha="center", va="center", fontsize=10,
            color="#7a7a7a")
    chips = []
    for i, R in enumerate(RODADAS):
        cx = 18 + 16 * i
        caixa = FancyBboxPatch((cx - 5, 45.6), 10, 3.2,
                               boxstyle="round,pad=0,rounding_size=1.0",
                               fc="white", ec="#c8c8c8", lw=1.2)
        ax.add_patch(caixa)
        txt = ax.text(cx, 47.2, f"{R['taxa']} TPS", ha="center", va="center",
                      fontsize=12, fontweight="bold", color="#9a9a9a")
        r1 = ax.text(cx, 43.3, f"{R['tps']} TPS", ha="center", va="center",
                     fontsize=10, fontweight="bold", color=VERDE, alpha=0)
        r2 = ax.text(cx, 41.3, f"latência {R['lat']} s", ha="center",
                     va="center", fontsize=10, fontweight="bold",
                     color=LARANJA, alpha=0)
        chips.append((caixa, txt, r1, r2))
    cont = []
    for cx, rot, cor in [(33, "enviadas", LARANJA), (50, "na fila", LARANJA),
                         (67, "confirmadas", VERDE)]:
        n = ax.text(cx, 36.4, "", ha="center", va="center", fontsize=22,
                    fontweight="bold", color=cor)
        ax.text(cx, 33.6, rot, ha="center", va="center", fontsize=10,
                color=TEXTO)
        cont.append(n)
    c.rotulo_reconstrucao(ax, "Reconstrução visual de dados agregados do "
                          "Caliper; não é gravação da rede. Tempo comprimido "
                          "(2 s de rede = 0,15 s); cada quadradinho = 8 transações.")

    porr = [[tk for tk in tokens if tk["r"] == i] for i in range(len(RODADAS))]

    def slot(rank):
        return lugares[LUGARES_FILA - 1 - rank]

    dyn = []

    def quadro(t):
        for a in dyn:
            a.remove()
        dyn.clear()
        ir = max([i for i, (s, _) in enumerate(janelas) if s <= t], default=None)
        for i, (caixa, txt, r1, r2) in enumerate(chips):
            ativa = ir == i and t < janelas[i][1]
            feita = t >= janelas[i][1]
            caixa.set_facecolor(to_rgba(AZUL, 0.12) if ativa else "white")
            caixa.set_edgecolor(AZUL if ativa else "#c8c8c8")
            txt.set_color(AZUL if ativa else (TEXTO if feita else "#9a9a9a"))
            al = c.ease((t - janelas[i][1]) / 0.3) if feita else 0
            r1.set_alpha(al)
            r2.set_alpha(al)
        ts = min(t, congela)   # no fim, a cena congela com a fila ainda ocupada
        if ir is None:
            taxa_txt.set_text("")
            for n in cont:
                n.set_text("")
        else:
            R, tk_r = RODADAS[ir], porr[ir]
            taxa_txt.set_text(f"{R['taxa']} TPS")
            env = sum(tk["spawn"] <= ts for tk in tk_r)
            saem = [tk for tk in tk_r if tk["saida"] is not None]
            conf = sum(tk["saida"] + VOO_REDE <= ts for tk in saem)
            cont[0].set_text(c.milhar(round(R["enviadas"] * env / len(tk_r))))
            ne = round(R["enviadas"] * env / len(tk_r))
            nc = round(R["confirmadas"] * conf / len(saem))
            cont[1].set_text(c.milhar(max(ne - nc, 0)))  # enviadas - confirmadas
            cont[2].set_text(c.milhar(nc))
        frac = (ts % TICK) / TICK
        for a, b in zip(xs[:-1], xs[1:]):
            dyn.extend(c.relogio(ax, (a + S + b) / 2 + 0.6, yc + 4.3, frac=frac))
        m = int((ts - VOO_REDE) // TICK)
        idade = ts - (m * TICK + VOO_REDE)
        novo = blocos.get(m, 0) > 0
        for i, n in enumerate(range(m - 2, m + 1)):
            br = (1 - c.ease(idade / 0.15)) if (n == m and novo) else 0.0
            dyn.extend(c.cubo(ax, xs[i], yb, S, k=blocos.get(n, 0), brilho=br))
        dyn.extend(c.confirmadas(ax, X_OK, yc,
                                 pulso=(1 - c.ease(idade / 0.15)) if novo else 0))
        for tk in tokens:
            if tk["spawn"] > ts:
                continue
            if ts < tk["chegada"]:
                x = 11.2 + (28.0 - 11.2) * (ts - tk["spawn"]) / VOO
                dyn.append(c.token(ax, x, yc, LARANJA))
            elif tk["saida"] is None or ts < tk["saida"]:
                rk = tk["ranks"]
                idx = max(i for i, (ti, _) in enumerate(rk) if ti <= ts)
                ti, rank = rk[idx]
                if rank >= LUGARES_FILA:
                    continue
                e = c.ease((ts - ti) / 0.08)
                al = 1.0
                if idx == 0:
                    x = 28.0 + (slot(rank) - 28.0) * e
                elif rk[idx - 1][1] >= LUGARES_FILA:
                    x, al = slot(rank), e
                else:
                    x = slot(rk[idx - 1][1]) + (slot(rank) - slot(rk[idx - 1][1])) * e
                if al > 0:
                    dyn.append(c.token(ax, x, yc, LARANJA, alpha=al))
            elif ts < tk["saida"] + VOO_REDE:
                rank = [r for ti, r in tk["ranks"] if ti < tk["saida"]][-1]
                u = (ts - tk["saida"]) / VOO_REDE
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
    resto = sum(tk["saida"] is None for tk in tokens)
    print(f"{saida}: {total:.1f} s; na fila ao final: {resto} quadradinhos; "
          f"rounds {[(round(a, 1), round(b, 1)) for a, b in janelas]}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "cenario_b.mp4")
