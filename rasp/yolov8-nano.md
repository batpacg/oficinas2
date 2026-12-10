---
title: "Reconhecimento de Imagem: YoloV8 Nano"
lang: pt
---

# Parte 1: o modelo

1. Modelo (rede neural). É uma função matemática que recebe uma imagem e devolve números: as posições das caixas e o score de cada classe. Tem duas partes:

arquitetura: a estrutura das camadas;
pesos: os milhões de números aprendidos que fazem a função funcionar.

Um arquivo de modelo guarda as duas coisas.

2. Runtime de inferência (motor). O arquivo do modelo não roda sozinho. Um programa precisa ler esse arquivo e executar as contas camada por camada na CPU ou na GPU. Esse programa é o runtime, ou motor. Cada motor só entende certos formatos de arquivo.

3. Python. É a linguagem usada para chamar o motor, alimentar o modelo com imagens e tratar o resultado. Liga todas as peças abaixo.

4. PyTorch. É um framework para criar, treinar e também executar modelos, ou seja, funciona como um motor. Seu formato nativo é o .pt. Por ser completo, ocupa muita RAM: 300 MB ou mais só para importar.

5. Dataset e COCO. Para os pesos terem valores úteis, o modelo é treinado com um dataset: imagens já anotadas por humanos ("aqui há uma pessoa, nesta caixa"). O COCO é um dataset público com cerca de 120 mil imagens de treino e 80 classes (pessoa, carro, cachorro etc.). Você não o usa diretamente, mas ele define o que o modelo pré-treinado sabe reconhecer.

6. YOLOv8 e o yolov8n.pt. YOLOv8 é uma arquitetura de detecção de objetos criada pela Ultralytics. O arquivo yolov8n.pt é essa arquitetura na versão nano (a menor, ~3,2 M de parâmetros, ~6 MB), com pesos treinados no COCO em PyTorch. Por isso:

detecta as 80 classes do COCO;
a saída tem 84 colunas (4 coordenadas + 80 scores);
para outras classes, seria preciso treinar com um dataset próprio.

7. Biblioteca ultralytics. É o pacote Python que carrega, treina e converte modelos YOLO. Depende do PyTorch.

# Parte 2: tirar o PyTorch do caminho

8. O problema. Com menos de 800 MB livres, o PyTorch sozinho consome boa parte da RAM do Pi. O modelo é pequeno, mas o motor é pesado. A solução é trocar de motor, e para isso é preciso trocar o formato do arquivo.

9. Conversão de formato (exportação). A ultralytics traduz o .pt (formato do PyTorch) para formatos que motores leves entendem. A conversão é feita no PC, porque exige o PyTorch. O modelo continua o mesmo: mesma arquitetura e mesmos pesos, só gravados em outro formato. Nesse passo também se fixa o tamanho de entrada, imgsz=320, que reduz o custo em cerca de 4× em relação a 640.

10. Formatos de destino:

ONNX (.onnx): formato aberto e padronizado, lido por vários motores.
NCNN (.param + .bin): formato do motor NCNN, feito para CPUs ARM.

11. Motores leves no Pi:

onnxruntime: executa arquivos .onnx.
ncnn: executa o formato NCNN e costuma ser mais rápido em ARM.

Qualquer um dos dois ocupa uma fração da RAM do PyTorch.

12. Quantização (opcional). É mais uma conversão, desta vez dos pesos: de float32 (4 bytes) para int8 (1 byte). O modelo fica menor e mais rápido, com pequena perda de precisão. É feita com onnxruntime.quantization ou com as ferramentas do ncnn.

# Parte 3: preparar o Pi

13. Raspberry Pi OS Lite 64-bit. O motor precisa rodar em um sistema operacional.

64-bit: onnxruntime e ncnn têm pacotes prontos para aarch64, mas não para armv7 (32 bits).
Lite: sem desktop, o que libera RAM.

14. Liberar memória. Como a RAM é o recurso escasso, três ajustes:

gpu_mem no config.txt: reduz a RAM reservada para a GPU.
systemctl: desliga serviços que não serão usados.
zram-tools: cria swap comprimida dentro da RAM, como margem de segurança.

15. Resfriamento. A inferência mantém a CPU em 100%. Acima de ~80 °C o Pi reduz o clock (throttling). Um dissipador ou ventoinha evita isso.

# Parte 4: o fluxo de execução, frame a frame

16. Câmera e driver. É de onde vêm as imagens. O sistema expõe a câmera via V4L2 ou libcamera. Para a câmera oficial CSI em sistemas recentes, pode ser preciso usar a biblioteca picamera2.

17. OpenCV (opencv-python-headless).

Lê os frames da câmera.
Faz o pré-processamento: converte cada frame para o formato que o modelo espera (320×320, RGB, valores de 0 a 1).

A versão headless não inclui dependências de interface gráfica.

18. Inferência. O motor (item 11) executa o modelo (item 10) sobre o frame preparado e devolve uma matriz de 2100 linhas × 84 colunas, com uma caixa candidata por linha.

19. numpy (pós-processamento). Manipula essa matriz:

encontra a classe com maior score em cada linha;
descarta candidatas com confiança baixa;
converte as coordenadas de 320×320 para o tamanho real do frame.

20. NMS (Non-Maximum Suppression). O modelo gera várias caixas sobrepostas para o mesmo objeto. Esse algoritmo mantém só a de maior confiança. Aqui é executado pelo OpenCV (NMSBoxes).

21. Resultado. Para cada objeto detectado: classe (índice no COCO), confiança e caixa. Depois o ciclo volta ao item 16 com o próximo frame.
