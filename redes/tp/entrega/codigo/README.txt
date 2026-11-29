TP de promoción, Redes 2C 2026: Taller 2, transmisión confiable

Protocolos (servidor y cliente en dos terminales):
  python dumb_server_recv.py [--loss p] [--seed s]
  python dumb_client_send.py
  (igual con stopandwait_* y slidingwindow_*)
  CHUNK_SIZE se puede cambiar con la variable de entorno CHUNK_SIZE (en cliente y servidor).

Experimento (requiere Python >= 3.11 y matplotlib):
  canal.py   emulador de enlace: proxy UDP con retardo, tasa y pérdidas
  python exp.py                  corre las mediciones y genera los gráficos en resultados/
  python exp.py --solo-graficos  rehace los gráficos desde resultados/exp1.json
