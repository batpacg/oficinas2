import os
import time
 
import cv2
 
INTERVALO = 1.0  # segundos entre fotos (1 fps)
PASTA = os.path.dirname(os.path.abspath(__file__))
DESTINO = os.path.join(PASTA, "pic.jpg")
TEMPORARIO = os.path.join(PASTA, "pic.tmp.jpg")
 
camera = cv2.VideoCapture(0)  # 0 = primeira câmera; tente 1, 2...
if not camera.isOpened():
    raise SystemExit("Não consegui abrir a câmera.")
 
print("Capturando... Ctrl+C para parar.")
proxima = time.monotonic()
 
try:
    while True:
        # lê sempre, para não acumular quadros antigos no buffer
        ok, quadro = camera.read()
        if not ok:
            print("Falha ao ler a câmera.")
            time.sleep(0.5)
            continue
 
        if time.monotonic() >= proxima:
            if cv2.imwrite(TEMPORARIO, quadro):
                try:
                    os.replace(TEMPORARIO, DESTINO)  # troca de uma vez
                except PermissionError:
                    pass  # Windows: arquivo em uso, fica para a próxima
            proxima = time.monotonic() + INTERVALO
except KeyboardInterrupt:
    print("\nEncerrado.")
finally:
    camera.release()
