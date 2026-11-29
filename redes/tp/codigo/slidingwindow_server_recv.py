import socket
import random
import argparse
import common

parser = argparse.ArgumentParser()

parser.add_argument("--file", type=str, default="out.bmp", help="Archivo a guardar")
parser.add_argument("--loss", type=float, default=0.01, help="Probabilidad de pérdida de un frame")
parser.add_argument("--seed", type=int, default=None, help="Semilla para la simulación de pérdidas")

args = parser.parse_args()
out_filename = args.file
random.seed(args.seed)

sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.bind(("0.0.0.0", 12002))

last_frame_received = -1


def receive_and_ack(out):
    global last_frame_received
    raw_data, addr = sock.recvfrom(common.SLIDINGWINDOW_DATA_FRAME_SIZE)
    (is_last, sequence_number, data) = common.decode_slidingwindow_data_frame(raw_data)

    if random.random() < args.loss:
        print(f"Simulando perdida de frame de datos")
        return False

    finished = False
    if sequence_number == last_frame_received + 1:
        out.write(data)
        out.flush()
        last_frame_received = sequence_number
        finished = is_last

    ack_frame = common.encode_slidingwindow_ack_frame(last_frame_received)
    if random.random() < args.loss:
        print(f"Simulando perdida de frame de acknowledgement")
    else:
        sock.sendto(ack_frame, addr)
    return finished


with open(out_filename, "wb") as out:
    while not receive_and_ack(out):
        pass
    print("ultimo frame -> terminamos")

    sock.settimeout(2)
    try:
        while True:
            receive_and_ack(out)
    except (socket.timeout, ConnectionResetError):
        pass

print(f"Descarga guardada en {out_filename}")
sock.close()
