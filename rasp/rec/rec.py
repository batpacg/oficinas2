#!/usr/bin/env python3
"""Classifica o item na frente da webcam usando CLIP (Roboflow serverless).

Dependências (Raspberry Pi OS):
    sudo apt install python3-opencv python3-requests
Uso:
    export ROBOFLOW_API_KEY="sua-chave"
    python3 classifica.py           # loop, 1 foto por segundo
    python3 classifica.py foto.jpg  # classifica um arquivo
"""

import base64
import math
import os
import sys
import time

import cv2
import requests
from dotenv import load_dotenv

load_dotenv(".env")

API_URL = "https://serverless.roboflow.com/clip/compare"
API_KEY = os.environ["ROBOFLOW_API_KEY"]
LIMIAR = 0.50  # abaixo disso, responde "incerto"
MAX_PROMPTS = 8  # limite de prompts por requisição do /clip/compare

# (frase para o CLIP, nome em português, categoria)
ITENS = [
    ("a photo of crumpled paper", "papel amassado", "reciclável"),
    ("a photo of a candy wrapper", "papel de bala", "reciclável"),
    ("a photo of a plastic bottle", "garrafa plástica", "reciclável"),
    ("a photo of an aluminum can", "lata de alumínio", "reciclável"),
    ("a photo of a cardboard box", "papelão", "reciclável"),
    ("a photo of a plastic bag", "sacola plástica", "reciclável"),
    ("a photo of a glass bottle", "garrafa de vidro", "reciclável"),
    ("a photo of a banana peel", "casca de banana", "orgânico"),
    ("a photo of an apple core", "resto de maçã", "orgânico"),
    ("a photo of food leftovers", "resto de comida", "orgânico"),
    ("a photo of a battery", "pilha", "eletrônico"),
    ("a photo of a printed circuit board", "placa de circuito", "eletrônico"),
    ("a photo of a cell phone", "celular", "eletrônico"),
    ("a photo of a cable", "cabo", "eletrônico"),
    ("a photo of earphones", "fone de ouvido", "eletrônico"),
    ("a photo of an empty table", "nada", "nenhum"),
]

sessao = requests.Session()


def classificar(jpg_bytes):
    """Recebe a imagem em bytes JPEG e devolve (item, categoria, probabilidade)."""
    img_b64 = base64.b64encode(jpg_bytes).decode()
    frases = [frase for frase, _, _ in ITENS]

    # a API aceita no máximo 8 prompts por requisição: manda em blocos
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

    # softmax com a escala 100 do CLIP
    exps = [math.exp(s * 100) for s in sim]
    total = sum(exps)
    probs = [e / total for e in exps]

    i = max(range(len(probs)), key=probs.__getitem__)
    _, nome, categoria = ITENS[i]
    if probs[i] < LIMIAR:
        return "incerto", "incerto", probs[i]
    return nome, categoria, probs[i]


def main():
    if len(sys.argv) > 1:
        with open(sys.argv[1], "rb") as f:
            nome, cat, p = classificar(f.read())
        print(f"{nome} | {cat} | {p:.0%}")
        return

    cam = cv2.VideoCapture(1)
    cam.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cam.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    try:
        while True:
            inicio = time.time()
            ok, frame = cam.read()
            if not ok:
                print("falha ao ler a webcam")
                time.sleep(1)
                continue
            _, jpg = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
            try:
                nome, cat, p = classificar(jpg.tobytes())
                print(f"{nome} | {cat} | {p:.0%}")
            except requests.RequestException as e:
                print(f"erro na API: {e}")
            time.sleep(max(0, 1 - (time.time() - inicio)))
    except KeyboardInterrupt:
        pass
    finally:
        cam.release()


if __name__ == "__main__":
    main()
