#!/usr/bin/env python3
"""
Classifica o item na frente da webcam usando CLIP (Roboflow serverless).

Dependências (Raspberry Pi OS):
    `sudo apt install python3-opencv python3-requests python3-serial`
    criar um arquivo `.env` com `ROBOFLOW_API_KEY="sua-chave"`.
Uso:
    `python3 classifica.py`
"""

import base64
import math
import os
import sys
import time
import serial
import threading

import cv2
import requests
from dotenv import load_dotenv
from pathlib import Path

# = Pré-Âmbulo =================================================================

load_dotenv(Path(__file__).resolve().parent / ".env")

API_URL = "https://serverless.roboflow.com/clip/compare"
API_KEY = os.environ["ROBOFLOW_API_KEY"]
LIMIAR = 0.50
MAX_PROMPTS = 8
INTERVALO = 0.1

ITENS = [
    # Para a paçoca.
    ("a photo of a candy wrapper", "papel de bala", "reciclável"),
    # Comum nos lixos da UTF.
    ("a photo of crumpled paper", "papel amassado", "reciclável"),
    ("a photo of a plastic bottle", "garrafa plástica", "reciclável"),
    ("a photo of a glass bottle", "garrafa de vidro", "reciclável"),
    ("a photo of a plastic bag", "sacola plástica", "reciclável"),
    ("a photo of adhesive tape", "fita adesiva", "reciclável"),
    # Indica só resto, mas funciona bem com maça ou banana inteira ainda.
    ("a photo of a banana peel", "casca de banana", "orgânico"),
    ("a photo of an apple core", "resto de maçã", "orgânico"),
    ("a photo of food leftovers", "resto de comida", "orgânico"),
    # Eletrônicos.
    ("a photo of a printed circuit board", "placa de circuito", "eletrônico"),
    ("a photo of a cell phone", "celular", "eletrônico"),
    ("a photo of a cable", "cabo", "eletrônico"),
    (
        "a photo of an electronic component",
        "componente eletrônico",
        "eletrônico",
    ),
    # Caso base.
    ("a photo of an empty table", "mesa vazia", "incerto"),
    ("a photo of an empty plate ", "prato vazio", "incerto"),
]

sessao = requests.Session()

# = States =====================================================================


class StateMachine:
    def __init__(self):
        self.classificacao = None
        self.categoria_atual = None
        self.contagem = 0
        self.condition = threading.Condition()
        self.encerrar = False
        self.aguardando_resposta = False

    def publicar(self, categoria):
        with self.condition:
            if categoria == "incerto":
                self.categoria_atual = None
                self.contagem = 0
                return

            if categoria == self.categoria_atual:
                self.contagem += 1
            else:
                self.categoria_atual = categoria
                self.contagem = 1

            print(f"Classificações: {categoria} | {self.contagem}/4")

            if self.contagem >= 4:
                self.classificacao = categoria
                self.aguardando_resposta = True
                self.condition.notify_all()

    def aguardar_serial(self):
        with self.condition:
            while self.aguardando_resposta and not self.encerrar:
                self.condition.wait(timeout=0.05)

    def obter(self):
        with self.condition:
            while self.classificacao is None and not self.encerrar:
                self.condition.wait(timeout=0.05)
            return self.classificacao

    def resetar(self):
        with self.condition:
            self.classificacao = None
            self.categoria_atual = None
            self.contagem = 0
            self.aguardando_resposta = False
            self.condition.notify_all()

    def parar(self):
        with self.condition:
            self.encerrar = True
            self.condition.notify_all()


estado = StateMachine()

# = ESP32 ======================================================================


CAT2CODE = {
    "incerto": 0,
    "reciclável": 1,
    "orgânico": 2,
    "eletrônico": 3,
}


def serial_worker(ser):
    while not estado.encerrar:
        categoria = estado.obter()

        if estado.encerrar:
            break

        if categoria is not None:
            message = bytes([CAT2CODE[categoria]])
            try:
                ser.write(message)
            except:
                continue
            print(f"Serial enviado: {categoria} | valor: {message[0]}")

            while not estado.encerrar:
                resposta = ser.readline()

                if resposta:
                    print(f"Serial recebido: {resposta!r}")
                    estado.resetar()
                    break


# = Classificação ==============================================================


def classificar(jpg_bytes):
    """
    Recebe a imagem em bytes JPEG e devolve (item, categoria, probabilidade).
    """
    img_b64 = base64.b64encode(jpg_bytes).decode()
    frases = [frase for frase, _, _ in ITENS]

    sim = []
    for k in range(0, len(frases), MAX_PROMPTS):
        corpo = {
            "api_key": API_KEY,
            "subject": {"type": "base64", "value": img_b64},
            "subject_type": "image",
            "prompt": frases[k : k + MAX_PROMPTS],
            "prompt_type": "text",
        }
        resp = sessao.post(API_URL, json=corpo, timeout=10)
        if not resp.ok:
            raise requests.HTTPError(f"{resp.status_code}: {resp.text[:300]}")
        sim += resp.json()["similarity"]

    exps = [math.exp(s * 100) for s in sim]
    total = sum(exps)
    probs = [e / total for e in exps]

    i = max(range(len(probs)), key=probs.__getitem__)
    _, nome, categoria = ITENS[i]
    if probs[i] < LIMIAR:
        return "incerto", "incerto", probs[i]
    return nome, categoria, probs[i]


def camera_worker():
    camera = cv2.VideoCapture(0)
    camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    # https://stackoverflow.com/questions/30032063/opencv-videocapture-lag-due-to-the-capture-buffer
    camera.set(cv2.CV_CAP_PROP_BUFFERSIZE, 1)

    try:
        while not estado.encerrar:
            estado.aguardar_serial()

            inicio = time.time()
            ok, frame = camera.read()

            if not ok:
                print("falha ao ler a webcam")
                time.sleep(1)
                continue

            _, imagem = cv2.imencode(
                ".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 85]
            )

            resumo_classificacao = ""

            try:
                nome, categoria, precisao = classificar(imagem.tobytes())
                resumo_classificacao = f"{nome} | {categoria} | {precisao:.0%}"
                print(resumo_classificacao)

                estado.publicar(categoria)

            except requests.RequestException as e:
                print(f"erro na API: {e}")

            imagem_arquivo = (
                resumo_classificacao + " - " + time.asctime() + ".jpg"
            )
            imagem_caminho = Path(__file__).resolve().parent / (
                "imagens/" + imagem_arquivo
            )
            if not cv2.imwrite(imagem_caminho, frame):
                raise OSError(f"Erro ao gravar a imagem em {imagem_caminho}")
            if not cv2.imwrite("/home/ecosorter/server/pic.jpg", frame):
                raise OSError(f"Erro ao gravar a imagem em {imagem_caminho}")

            time.sleep(max(0, INTERVALO - (time.time() - inicio)))

    finally:
        camera.release()


# = Main =======================================================================


def main():
    port = sys.argv[1] if len(sys.argv) > 1 else "/dev/ttyACM0"
    ser = serial.Serial(port, 115200, timeout=0.1)

    thread_camera = threading.Thread(target=camera_worker)
    thread_serial = threading.Thread(target=serial_worker, args=(ser,))

    thread_camera.start()
    thread_serial.start()

    try:
        while True:
            time.sleep(1)

    except KeyboardInterrupt:
        pass

    finally:
        estado.parar()
        thread_camera.join()
        thread_serial.join()
        ser.close()


if __name__ == "__main__":
    main()
