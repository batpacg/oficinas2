#!/usr/bin/env python3
"""Mantém a webcam aberta e salva uma foto a cada Espaço. Ctrl+C sai."""

import os
import select
import sys
import termios
import tty
from datetime import datetime

import cv2

camera = cv2.VideoCapture(2)
camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

if not camera.isOpened():
    sys.exit("Não consegui abrir a câmera")

fd = sys.stdin.fileno()
config_antiga = termios.tcgetattr(fd)

print("Espaço = tirar foto | Ctrl+C = sair")

import base64
import requests
import dotenv
import math

dotenv.load_dotenv(".env")

sessao = requests.session()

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


from pathlib import Path
from time import ctime

try:
    tty.setcbreak(
        fd
    )  # lê teclas sem precisar de Enter (Ctrl+C continua funcionando)
    while True:
        ok, frame = (
            camera.read()
        )  # lê sempre, para o buffer não ficar com frames velhos
        if not ok:
            continue

        if select.select([fd], [], [], 0)[0]:
            if os.read(fd, 1) == b" ":
                _, imagem = cv2.imencode(
                    ".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 85]
                )
                nome, categoria, precisao = classificar(imagem.tobytes())
                resumo_classificacao = f"{nome} | {categoria} | {precisao:.0%}"
                cv2.imwrite(
                    Path("./imagens/") / (resumo_classificacao + ctime() + ".jpg"), frame
                )
                print(f"Salvo: {nome}")

except KeyboardInterrupt:
    pass
finally:
    termios.tcsetattr(fd, termios.TCSADRAIN, config_antiga)
    camera.release()
    print("\nEncerrado")
