"""
Experimento 1: throughput de stop and wait vs sliding window en un enlace con
retardo y tasa finita (emulado con canal.py).

Enlace: 2 Mbit/s, retardo de propagación 10 ms por sentido (RTT = 20 ms).
Frame de datos: 3+4 bytes de header + 256 de datos = 263 bytes
  -> T_tx = 263*8 / 2e6 = 1.05 ms
  -> producto ancho de banda x retardo = 2e6 * 21.05e-3 = 42100 bits ~ 20 frames

Parte A: tamaño de ventana W en {1, ..., 64}, sin pérdidas.
         Goodput teórico = min(W * L / (T_tx + RTT), R * L / F)
Parte B: probabilidad de pérdida p en ambos sentidos, timeout = 100 ms.

Cada transferencia levanta el servidor, canal.py y el cliente, y lee del
cliente el tiempo y las retransmisiones.

Uso: python exp.py                 -> mide y grafica
     python exp.py --solo-graficos -> rehace las figuras desde resultados/exp1.json
"""
import json
import os
import re
import statistics
import subprocess
import sys
import tempfile
import time
from collections import defaultdict
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

AQUI = Path(__file__).resolve().parent
RESULTADOS = AQUI / "resultados"
RESULTADOS.mkdir(exist_ok=True)
ARCHIVO = AQUI / "tux.bmp"
PUERTO_SERVIDOR = {"stopandwait": 12001, "slidingwindow": 12002}
PUERTO_CANAL = 13000

DELAY = 0.010
RATE = 2e6
REPS = 3
REPS_PERDIDAS = 2
WINDOWS = [1, 2, 4, 8, 12, 16, 20, 24, 32, 48, 64]
LOSSES = [0.0, 0.001, 0.005, 0.01, 0.02, 0.05, 0.10]

DATOS_BITS = ARCHIVO.stat().st_size * 8

canal = {"delay": DELAY, "rate": RATE, "idle_exit": 1}
res = {"parametros": {"delay": DELAY, "rate": RATE, "archivo_bytes": ARCHIVO.stat().st_size, "frames": -(-ARCHIVO.stat().st_size // 256)},
       "ventana": [], "perdidas": []}


def opciones(d):
    return [x for k, v in d.items() for x in (f"--{k.replace('_', '-')}", str(v))]


def transferir(protocolo, cliente, canal_opts):
    """Servidor (sin pérdidas propias) <- canal.py <- cliente. Devuelve tiempo,
    retransmisiones y si el archivo llegó idéntico."""
    fd, nombre = tempfile.mkstemp(suffix=".bmp")
    os.close(fd)
    salida = Path(nombre)
    # la salida del servidor va a un archivo: un PIPE sin leer se llena y lo bloquea
    log = tempfile.TemporaryFile()
    srv = subprocess.Popen([sys.executable, f"{protocolo}_server_recv.py", "--file", str(salida), "--loss", "0"],
                           cwd=AQUI, stdout=log, stderr=subprocess.STDOUT)
    can = subprocess.Popen([sys.executable, "canal.py", "--listen-port", str(PUERTO_CANAL),
                            "--server-port", str(PUERTO_SERVIDOR[protocolo])] + opciones(canal_opts),
                           cwd=AQUI, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(0.6)
    cli = subprocess.run([sys.executable, f"{protocolo}_client_send.py", "--file", str(ARCHIVO),
                          "--port", str(PUERTO_CANAL)] + opciones(cliente),
                         cwd=AQUI, capture_output=True, text=True, timeout=300)
    for proc in (srv, can):
        try:
            proc.wait(timeout=8)
        except subprocess.TimeoutExpired:
            proc.kill()
    log.close()
    m = re.search(r"terminada en ([\d.]+) s \(\d+ frames enviados, (\d+) retrans", cli.stdout)
    identico = salida.read_bytes() == ARCHIVO.read_bytes()
    salida.unlink()
    return {"tiempo": float(m.group(1)) if m else None, "retransmisiones": int(m.group(2)) if m else None,
            "identico": identico}


def guardar_json(nombre, datos):
    (RESULTADOS / nombre).write_text(json.dumps(datos, indent=2, ensure_ascii=False), encoding="utf-8")


def medir(protocolo, cliente, canal_opts, etiqueta):
    r = transferir(protocolo, cliente, canal_opts)
    fila = {"etiqueta": etiqueta, "protocolo": protocolo, **cliente, **{f"canal_{k}": v for k, v in canal_opts.items()},
            "tiempo": r["tiempo"], "retransmisiones": r["retransmisiones"], "identico": r["identico"],
            "goodput_bps": DATOS_BITS / r["tiempo"] if r["tiempo"] else None}
    print(f"{etiqueta:28s} t={fila['tiempo']}  goodput={fila['goodput_bps'] and fila['goodput_bps'] / 1e3:.0f} kbit/s  "
          f"retx={fila['retransmisiones']}  ok={fila['identico']}", flush=True)
    return fila


AZUL, NARANJA, AQUA = "#2a78d6", "#eb6834", "#1baf7a"
TEXTO, MUTED, GRID, FONDO = "#0b0b0b", "#52514e", "#e1e0d9", "#fcfcfb"

plt.rcParams.update({
    "font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": TEXTO, "xtick.color": MUTED,
    "ytick.color": MUTED, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8,
    "axes.spines.top": False, "axes.spines.right": False, "figure.facecolor": FONDO,
    "axes.facecolor": FONDO, "lines.linewidth": 2, "lines.solid_capstyle": "round",
})

L, F, ACK = 256 * 8, 263 * 8, 4 * 8
T_TX = F / RATE
RTT = 2 * DELAY + ACK / RATE


def kbps(x):
    return x / 1e3


def medir_todo():
    # Parte A: ventana
    for rep in range(REPS):
        res["ventana"].append(medir("stopandwait", {"timeout": 0.5}, canal, f"S&W rep{rep}"))
        for w in WINDOWS:
            res["ventana"].append(medir("slidingwindow", {"timeout": 0.5, "window_size": w}, canal, f"SW W={w} rep{rep}"))
        guardar_json("exp1.json", res)

    # Parte B: pérdidas
    for rep in range(REPS_PERDIDAS):
        for p in LOSSES:
            c = {**canal, "loss": p, "seed": 100 + rep}
            res["perdidas"].append(medir("stopandwait", {"timeout": 0.1}, c, f"S&W p={p} rep{rep}"))
            for w in (8, 32):
                res["perdidas"].append(medir("slidingwindow", {"timeout": 0.1, "window_size": w}, c, f"SW W={w} p={p} rep{rep}"))
            guardar_json("exp1.json", res)


def graficar():
    d = json.loads((RESULTADOS / "exp1.json").read_text(encoding="utf-8"))
    # Parte A
    por_w = defaultdict(list)
    saw = []
    for f in d["ventana"]:
        if not f["goodput_bps"]:
            continue
        if f["protocolo"] == "stopandwait":
            saw.append(f["goodput_bps"])
        else:
            por_w[f["window_size"]].append(f["goodput_bps"])
    ws = sorted(por_w)
    med = [statistics.mean(por_w[w]) for w in ws]
    lo = [statistics.mean(por_w[w]) - min(por_w[w]) for w in ws]
    hi = [max(por_w[w]) - statistics.mean(por_w[w]) for w in ws]

    # RTT efectivo: lo que realmente tarda un ciclo frame+ack medido con S&W (incluye overhead de Python)
    t_ciclo_saw = L / statistics.mean(saw)
    teo = [min(w * L / (T_TX + RTT), RATE * L / F) for w in range(1, 65)]
    teo_ef = [min(w * L / t_ciclo_saw, RATE * L / F) for w in range(1, 65)]

    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    ax.plot(range(1, 65), [kbps(x) for x in teo], color=MUTED, linewidth=1.5,
            label=f"Teórico: min(W·L/(T_tx+RTT), R·L/F), RTT={RTT * 1e3:.1f} ms")
    ax.plot(range(1, 65), [kbps(x) for x in teo_ef], color=AQUA,
            label=f"Teórico con ciclo medido en S&W ({t_ciclo_saw * 1e3:.1f} ms)")
    ax.errorbar(ws, [kbps(x) for x in med], yerr=[[kbps(x) for x in lo], [kbps(x) for x in hi]], fmt="o",
                color=AZUL, ms=6, mec=FONDO, mew=1.5, capsize=3, linewidth=1.5, label="Sliding window medido (media, mín–máx)")
    ax.plot([1], [kbps(statistics.mean(saw))], "s", color=NARANJA, ms=8, mec=FONDO, mew=1.5,
            label="Stop and wait medido")
    ax.axvline((T_TX + RTT) / T_TX, color=GRID, linewidth=1)
    ax.annotate(f"BDP ≈ {(T_TX + RTT) / T_TX:.0f} frames", ((T_TX + RTT) / T_TX, kbps(RATE * L / F) * 0.35),
                xytext=(4, 0), textcoords="offset points", color=MUTED, fontsize=9)
    ax.set_xlabel("Tamaño de ventana W (frames)")
    ax.set_ylabel("Goodput (kbit/s)")
    ax.set_title("Goodput vs. tamaño de ventana (2 Mbit/s, RTT 20 ms, sin pérdidas)", loc="left", color=TEXTO, fontsize=11)
    ax.set_ylim(0, kbps(RATE) * 1.05)
    ax.set_xlim(0, 66)
    ax.legend(frameon=False, fontsize=8.5, loc="lower right")
    fig.tight_layout()
    fig.savefig(RESULTADOS / "exp1_ventana.png", dpi=180)

    # Parte B
    series = defaultdict(lambda: defaultdict(list))
    for f in d["perdidas"]:
        clave = "Stop and wait" if f["protocolo"] == "stopandwait" else f"Sliding window W={f['window_size']}"
        if f["goodput_bps"]:
            series[clave][f["canal_loss"]].append(f["goodput_bps"])
    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    for (nombre, color) in (("Sliding window W=32", AZUL), ("Sliding window W=8", AQUA), ("Stop and wait", NARANJA)):
        ps = sorted(series[nombre])
        ys = [kbps(statistics.mean(series[nombre][p])) for p in ps]
        ax.plot([p * 100 for p in ps], ys, "-o", color=color, ms=6, mec=FONDO, mew=1.5, label=nombre)
    ax.set_xlabel("Probabilidad de pérdida por frame, en cada sentido (%)")
    ax.set_ylabel("Goodput (kbit/s)")
    ax.set_title("Goodput vs. pérdidas (timeout 100 ms, RTT 20 ms)", loc="left", color=TEXTO, fontsize=11)
    ax.set_ylim(bottom=0)
    ax.set_xlim(-0.3, 10.5)
    ax.legend(frameon=False, fontsize=8.5)
    fig.tight_layout()
    fig.savefig(RESULTADOS / "exp1_perdidas.png", dpi=180)

    resumen = {"t_tx_ms": T_TX * 1e3, "rtt_ms": RTT * 1e3, "ciclo_saw_ms": t_ciclo_saw * 1e3,
               "saw_kbps": kbps(statistics.mean(saw)),
               "ventana": {w: {"medido_kbps": kbps(m), "teorico_kbps": kbps(min(w * L / (T_TX + RTT), RATE * L / F)),
                               "teorico_ef_kbps": kbps(min(w * L / t_ciclo_saw, RATE * L / F))} for w, m in zip(ws, med)},
               "perdidas": {n: {p: kbps(statistics.mean(v)) for p, v in sorted(s.items())} for n, s in series.items()}}
    (RESULTADOS / "exp1_resumen.json").write_text(json.dumps(resumen, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(resumen, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    if "--solo-graficos" not in sys.argv:
        medir_todo()
    graficar()
