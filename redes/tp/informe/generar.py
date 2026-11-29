"""
Genera el informe en PDF a partir de mi_informe.md, y el ZIP con el código.

El texto del .md no se modifica: solo se le da formato (encabezado, consignas,
figuras numeradas) y las expresiones matemáticas se pasan a LaTeX (KaTeX).

Uso: python generar.py   -> informe.html, ../entrega/informe.pdf y ../entrega/codigo.zip
"""
import html
import re
import subprocess
import zipfile
from pathlib import Path

import markdown

AQUI = Path(__file__).resolve().parent
TP = AQUI.parent
CODIGO = TP / "codigo"
MD = AQUI / "mi_informe.md"
CHROME = Path("C:/Program Files/Google/Chrome/Application/chrome.exe")
KATEX = "https://cdnjs.cloudflare.com/ajax/libs/KaTeX/0.16.9"

CSS = """
  @page { size: A4; margin: 18mm 17mm 18mm 17mm; }
  body { font-family: "Segoe UI", Arial, sans-serif; font-size: 10.5pt; line-height: 1.45; color: #111; background: #fff; }
  h1 { font-size: 19pt; margin: 0 0 2px; }
  h2 { font-size: 13.5pt; margin: 20px 0 6px; border-bottom: 1px solid #ccc; padding-bottom: 2px; page-break-after: avoid; }
  h3 { font-size: 11.5pt; margin: 14px 0 4px; page-break-after: avoid; }
  h4 { font-size: 10.5pt; margin: 12px 0 3px; page-break-after: avoid; }
  p { margin: 5px 0; text-align: justify; }
  .sub { color: #555; margin-bottom: 14px; }
  code { font-family: Consolas, monospace; font-size: 9.3pt; background: #f3f3f1; padding: 0 3px; border-radius: 3px; }
  .consigna { color: #444; font-style: italic; border-left: 3px solid #d8d6cf; padding: 1px 0 1px 9px; margin: 10px 0 4px; }
  .consigna b { font-style: normal; color: #111; }
  .prompt { font-family: Consolas, monospace; font-size: 9.2pt; background: #f6f6f4; border-left: 3px solid #bbb; padding: 4px 9px; text-align: left; }
  figure { margin: 10px 0; text-align: center; page-break-inside: avoid; }
  figure img { max-width: 100%; }
  figcaption { font-size: 9pt; color: #444; margin-top: 3px; }
  ul { margin: 4px 0 4px 20px; padding: 0; } li { margin: 3px 0; text-align: justify; }
  .katex-display { margin: 8px 0; }
  .pb { page-break-before: always; }
"""

ENCABEZADO = """<h1>Trabajo práctico de promoción</h1>
<div class="sub">Redes de Comunicaciones y Cómputo Distribuido – 2do cuatrimestre 2026<br>
Taller elegido: <b>Taller 2 – Protocolos de transmisión confiable</b><br>
Alumno: <b>Bruno Tievoli</b> &nbsp;·&nbsp; LU: <b>838/22</b></div>"""

# Expresiones matemáticas escritas "crudas" en el .md -> LaTeX. Se aplican solo
# antes de la sección 6 (el anexo cita prompts textuales y no se toca).
MATES = [
    ("goodput(W) = min(W · L / (T_tx + RTT), R · L / F)",
     r"$$\text{goodput}(W) = \min\left(\frac{W \cdot L}{T_{tx} + RTT},\ \frac{R \cdot L}{F}\right)$$"),
    ("T_tx ≈ 1,05 ms", r"$T_{tx} \approx 1{,}05$ ms"),
    ("T_tx", r"$T_{tx}$"),
    ("R = 2 Mbit/s", r"$R = 2$ Mbit/s"),
    ("W ≈ 22", r"$W \approx 22$"),
    ("con L y F los bits", r"con $L$ y $F$ los bits"),
    ("LFR +1", r"$LFR + 1$"),
    ("loss < 100%", r"$loss < 100\%$"),
    ("son >= que", r"son $\geq$ que"),
    ("ancho de banda x retardo", r"ancho de banda $\times$ retardo"),
    ("W frames por ciclo", r"$W$ frames por ciclo"),
    ("linealmente con W,", r"linealmente con $W$,"),
]
MATES_RE = [(r"\bW = (\d+)\b", r"$W = \1$")]
CODIGO_INLINE = [("--loss 0", "`--loss 0`")]

CONSIGNAS = ("a-c) Ver el código", "a) Repetir los pasos", "b) Modificar el protocolo",
             "c) Comprobar que una vez", "d) ¿Qué condiciones", "a-b) Ver brevemente",
             "Probar cambiar el CHUNK_SIZE")

FIGURAS = {  # archivo -> (ancho, epígrafe si el alt del .md no dice nada)
    "ej_2_1_dumb.png": ("92%", "Protocolo dumb con pérdidas"),
    "ej_2_2a_saw_original.png": ("92%", "Stop and wait original (sin número de secuencia) con pérdidas"),
    "opc_chunk_size.png": ("90%", "Protocolo dumb con distintos CHUNK_SIZE"),
    "exp1_ventana.png": ("76%", None),
    "exp1_perdidas.png": ("72%", None),
}

LIMITES = {"1. Introducción": 200, "3. Ejercicio opcional": 400,
           "4. Experimento adicional": 400, "5. Conclusiones": 200}


def a_latex(texto):
    """Reemplaza las expresiones por LaTeX protegido con marcadores, para que
    markdown no toque los _ ni los \\."""
    guardadas = []

    def guardar(s):
        guardadas.append(s)
        return f"\x00{len(guardadas) - 1}\x00"

    for a, b in MATES:
        texto = texto.replace(a, guardar(b))
    for a, b in MATES_RE:
        texto = re.sub(a, lambda m: guardar(m.expand(b)), texto)
    for a, b in CODIGO_INLINE:
        texto = texto.replace(a, b)
    return texto, guardadas


def restaurar(s, guardadas):
    return re.sub("\x00(\\d+)\x00", lambda m: html.escape(guardadas[int(m.group(1))], quote=False), s)


def formatear(cuerpo_html):
    n_fig = 0

    def figura(m):
        nonlocal n_fig
        n_fig += 1
        alt, src = m.group(1), m.group(2)
        ancho, defecto = FIGURAS.get(Path(src).name, ("85%", None))
        epigrafe = alt if alt and alt != "alt text" else (defecto or "")
        return (f'<figure><img src="{src}" style="width:{ancho}">'
                f'<figcaption>Figura {n_fig}: {epigrafe}</figcaption></figure>')

    s = re.sub(r'<p><img alt="([^"]*)" src="([^"]+)" ?/?></p>', figura, cuerpo_html)

    def parrafo(m):
        t = m.group(1)
        if t.startswith(CONSIGNAS):
            t = re.sub(r"^([a-d](?:-[a-d])?\))", lambda x: f"<b>{x.group(1).replace('-', '–')}</b>", t)
            return f'<p class="consigna">{t}</p>'
        if t.startswith(("&quot;", '"', "“")):
            # la cita va en el recuadro; si sigue texto después de las comillas, va aparte
            m2 = re.match(r'^((?:&quot;|")(?:.*?)(?:&quot;|"))(.*)$', t, flags=re.S)
            cita, resto = (m2.group(1), m2.group(2).strip()) if m2 else (t, "")
            return f'<p class="prompt">{cita}</p>' + (f"<p>{resto}</p>" if resto else "")
        t = re.sub(r"^([a-d](?:-[a-d])?\))", lambda x: f"<b>{x.group(1).replace('-', '–')}</b>", t)
        return f"<p>{t}</p>"

    return re.sub(r"<p>(.*?)</p>", parrafo, s, flags=re.S)


def contar_palabras(md):
    """Palabras por sección (##), sin títulos, imágenes ni marcas de markdown."""
    res = {}
    for bloque in re.split(r"^## ", md, flags=re.M)[1:]:
        titulo, _, cuerpo = bloque.partition("\n")
        cuerpo = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", cuerpo)
        cuerpo = "\n".join(l for l in cuerpo.splitlines() if not l.startswith("#"))
        res[titulo.strip()] = len(re.sub(r"[`*]", "", cuerpo).split())
    return res


def construir_html():
    md = MD.read_text(encoding="utf-8")
    # el encabezado (#, ##, ### iniciales) se reemplaza por ENCABEZADO
    md = md[md.index("## 1. Introducción"):]
    antes, anexo = md.split("## 6.", 1)
    antes, guardadas = a_latex(antes)
    cuerpo = markdown.markdown(antes, extensions=["extra"])
    cuerpo = formatear(restaurar(cuerpo, guardadas))
    anexo_html = formatear(markdown.markdown("## 6." + anexo, extensions=["extra"]))
    anexo_html = anexo_html.replace("<h2>6.", '<h2 class="pb">6.', 1)
    return f"""<!doctype html>
<html lang="es"><head><meta charset="utf-8"><title>TP Promoción – Transmisión confiable</title>
<link rel="stylesheet" href="{KATEX}/katex.min.css">
<style>{CSS}</style></head><body>
{ENCABEZADO}
{cuerpo}
<div class="sin-mates">{anexo_html}</div>
<script src="{KATEX}/katex.min.js"></script>
<script src="{KATEX}/contrib/auto-render.min.js"></script>
<script>renderMathInElement(document.body, {{
  delimiters: [{{left: "$$", right: "$$", display: true}}, {{left: "$", right: "$", display: false}}],
  ignoredClasses: ["sin-mates"], throwOnError: false}});</script>
</body></html>
"""


ARCHIVOS_ZIP = ["common.py", "tux.bmp",
                "dumb_client_send.py", "dumb_server_recv.py",
                "stopandwait_client_send.py", "stopandwait_server_recv.py",
                "slidingwindow_client_send.py", "slidingwindow_server_recv.py",
                "canal.py", "exp.py"]

README = """TP de promoción, Redes 2C 2026: Taller 2, transmisión confiable

Protocolos (servidor y cliente en dos terminales):
  python dumb_server_recv.py [--loss p] [--seed s]
  python dumb_client_send.py
  (igual con stopandwait_* y slidingwindow_*)
  CHUNK_SIZE se puede cambiar con la variable de entorno CHUNK_SIZE (en cliente y servidor).

Experimento (requiere Python >= 3.11 y matplotlib):
  canal.py   emulador de enlace: proxy UDP con retardo, tasa y pérdidas
  python exp.py                  corre las mediciones y genera los gráficos en resultados/
  python exp.py --solo-graficos  rehace los gráficos desde resultados/exp1.json
"""


def main():
    src = AQUI / "informe.html"
    src.write_text(construir_html(), encoding="utf-8")
    out = TP / "entrega"
    out.mkdir(exist_ok=True)
    pdf = out / "informe.pdf"
    subprocess.run([str(CHROME), "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                    "--virtual-time-budget=15000", f"--print-to-pdf={pdf}", src.as_uri()],
                   check=True, capture_output=True)
    # el zip se arma desde entrega/codigo, que es la versión que se entrega
    with zipfile.ZipFile(out / "codigo.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted((out / "codigo").rglob("*")):
            if f.is_file() and "__pycache__" not in f.parts:
                z.write(f, f.relative_to(out).as_posix())
        n = len(z.namelist())
    print(f"{pdf} ({pdf.stat().st_size // 1024} KB), codigo.zip ({n} archivos)")
    for sec, w in contar_palabras(MD.read_text(encoding="utf-8")).items():
        lim = next((v for k, v in LIMITES.items() if sec.startswith(k)), None)
        estado = "" if lim is None else (f"/ {lim}  OK" if w <= lim else f"/ {lim}  SE PASA por {w - lim}")
        print(f"   {w:4d} {estado:20s} {sec}")


if __name__ == "__main__":
    main()
