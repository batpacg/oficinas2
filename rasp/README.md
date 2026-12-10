# Raspberry

## Servidor

### Conexão Sem Fio

Para se conectar remotamente ao servidor, é necessário, primeiro, saber seu
endereço na rede local. Isso pode ser feito pelo seguinte comando:
```bash
sudo nmap -sn 192.168.0.1/24
```
Entretanto, esse comando exige uma rede privada.

Caso funcione, o seguinte comando pode ser usado para se conectar ao servidor:
```bash
ssh ecosorter@192.168.0.55
```

O sistema operacional baseado em Debian oficial do Raspberry conta com uma
configuração padrão de mDNS que identifica o dispositivo na rede local com um
nome igual ao seu hostname. Entretanto, a rede em questão deve estar
corretamente configurada e os dispositivos que começarão a conexão também
devem.

Caso esse seja o caso, basta usar esse comando:
```bash
ssh usuario@hostname.local
```

### Conexão por Fio

todo

## Reconhecimento de Imagem

**1° opção**:
modelo leve como mobile net v2 ou yolo nano

https://www.kaggle.com/datasets/alistairking/recyclable-and-household-waste-classification?resource=download

**2° opção**:
usar a api do roboflow e um modelo treinado por api

model_id="waste-classifier-louut/1"
https://roboflow.com/pricing

**3° opção**:
rodar um modelo (pré-treinado + dataset ou pronto) mais robusto num
desktop/laptop e se conectar por api.

https://huggingface.co/ysfad/openclip-finetune-waste
https://www.kaggle.com/datasets/alistairking/recyclable-and-household-waste-classification?resource=download
https://www.kaggle.com/datasets/spellsharp/garbage-data/data

### Sobre o contexto das tecnologias de reconhecimento de imagem

Um "software de reconhecimento de imagem" é algo muito genérico, pois todas as
seguintes funcionalidades e qualquer mistura delas pode definir um "software de
reconhecimento de imagem": classificação, segmentação, detecção,
pose/pontos-chave e rastreamento.

Detecção diz respeito a encontrar um objeto numa imagem e dizer a região
aproximada onde se encontra. Segmentação é definir com precisão a borda do
objeto, pixel a pixel. Classificação é dizer o que é esse objeto ou a qual
classe específica pertence. Rastreamento, quando analizando quadros em
sequência, é dizer se é o objeto do quando anterior, se está se movendo e para
onde está indo. Pose/Pontos-chave é dividir o objeto reconhecido em partes.

No nosso caso, queremos algo simples que analize imagens e não vídeos. Que
encontre na imagem o objeto e então o classifique. Não há necessidade de
rastreamento, encontrar pontos-chave ou encontrar sua borda com precisão.

Poucos quadros por segundo, para garantir que o Raspberry de 1GB de ram
aguentará a carga.

## Lembrar

Proposta de algoritmo:
- Se detecta um item, começa a tentar classficar.
- Se, antes de terminar a classificação, ele desaparecer, julgar como retirado
  e cancelar.

Dúvida: colocar algoritmos que agem sobre as classificações no rasp ou no
esp32?
