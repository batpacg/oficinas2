https://docs.roboflow.com/deployment/roboflow-cloud/serverless-api


Primeiro, um esclarecimento: o Roboflow não tem uma lista de modelos exclusiva do free tier. A página de preços não indica nenhuma restrição por plano. Todos os modelos da Serverless Cloud API ficam disponíveis, e cada um cobra uma taxa por imagem. Os modelos de linguagem visual são a exceção: são cobrados pelo tempo de execução. O free tier só limita o total de créditos, que são 10 por mês.

## Modelos disponíveis (créditos por 1.000 imagens)

| Tarefa | Arquiteturas | Créditos/1K imagens |
|---|---|---|
| **Classificação** | ViT (B/16), ResNet (18/34/50/101), DINOv3 Probe | 0,0625 (DINOv3 Base: 0,125) |
| Detecção de objetos | RF-DETR, YOLO26, YOLOv12, v11, v10, v9, v8, v7, v5, YOLOLite, YOLO-NAS | 0,125 (Nano) a 0,3125 (2XL) |
| Segmentação de instância | RF-DETR Seg, YOLO26/v11/v8/v5 Seg, YOLACT | 0,1875 a 0,3125 |
| Segmentação semântica | YOLO26 Semantic Seg, DeepLabV3+ | 0,25 |
| Keypoints | RF-DETR Keypoint, YOLO26/v11/v8 Pose | 0,125 a 0,25 |
| Detecção por texto (sem treino) | YOLO-World, Roboflow Instant, Grounding DINO, OWLv2 | 0,1875 a 0,75 |
| Segment Anything | SAM 2, SAM 3, SAM | 0,3125 a 0,5 |
| OCR | PP-OCR, TrOCR, DocTR, EasyOCR | 0,125 a 0,375 |
| Embeddings | CLIP, Perception Encoder | 0,125 a 0,3125 |
| Profundidade | Depth Anything V2/V3 | 0,3125 a 0,75 |
| Modelos de linguagem visual | PaliGemma 2, Florence 2, Qwen2.5/3 VL, Qwen3.5, SmolVLM, Moondream, Gemma 4 e outros | 1 crédito por 500 s de execução |

Classificação é a tarefa mais barata. Com 10 créditos dá para classificar cerca de 160 mil imagens por mês. Requisições que falham com 402, 408, 409, 423, 429 ou 5xx não gastam créditos, mas 401, 403 e 404 gastam.

Essa tabela lista **arquiteturas**. O que você passa na chamada é um `model_id` concreto, no formato `projeto/versão`. Ele pode vir de um modelo que você treinou ou de um modelo público do Universe.

## Exemplo: classificador de lixo do Universe

Para o exemplo usei o modelo público **Garbage classification**, de classificação com licença CC BY 4.0. O ID dele é `garbage-classification-7wc33/1`. Não testei o modelo, então não sei quais classes ele devolve nem qual a acurácia.

### curl

```bash
# Imagem local, enviada em base64 no corpo
base64 -w0 casca_banana.jpg | curl -X POST \
  "https://serverless.roboflow.com/garbage-classification-7wc33/1" \
  -H "Authorization: Bearer $ROBOFLOW_API_KEY" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  --data-binary @-

# Imagem já hospedada, passada por URL
curl -X POST \
  "https://serverless.roboflow.com/garbage-classification-7wc33/1?image=https://exemplo.com/foto.jpg" \
  -H "Authorization: Bearer $ROBOFLOW_API_KEY"
```

No macOS, troque `base64 -w0` por `base64 -i casca_banana.jpg`.

### Python com o SDK oficial

```python
# pip install inference-sdk
import os
from inference_sdk import InferenceHTTPClient, InferenceConfiguration

client = InferenceHTTPClient(
    api_url="https://serverless.roboflow.com",
    api_key=os.environ["ROBOFLOW_API_KEY"],
).configure(InferenceConfiguration(api_key_transport="header"))

r = client.infer("casca_banana.jpg", model_id="garbage-classification-7wc33/1")
print(r["top"], r["confidence"])
for p in r["predictions"]:
    print(f'{p["class"]:<15} {p["confidence"]:.3f}')
```

### Python só com `requests` (equivalente ao curl)

```python
import base64, os, requests

with open("casca_banana.jpg", "rb") as f:
    img_b64 = base64.b64encode(f.read())

resp = requests.post(
    "https://serverless.roboflow.com/garbage-classification-7wc33/1",
    headers={
        "Authorization": f"Bearer {os.environ['ROBOFLOW_API_KEY']}",
        "Content-Type": "application/x-www-form-urlencoded",
    },
    data=img_b64,
    timeout=30,
)
resp.raise_for_status()
print(resp.json())
```

### Formato da resposta

Este exemplo é ilustrativo, para um classificador de rótulo único. As classes reais dependem do modelo.

```json
{
  "predictions": [
    {"class": "biological", "class_id": 0, "confidence": 0.91},
    {"class": "paper", "class_id": 3, "confidence": 0.04}
  ],
  "top": "biological",
  "confidence": 0.91,
  "prediction_type": "ClassificationModel"
}
```

Antes de usar, abra a [página do modelo no Universe](https://universe.roboflow.com/dogs-s3xm8/garbage-classification-7wc33/model/1) e teste com algumas fotos suas pela própria interface. Assim você vê se as classes servem para o seu caso. Se não servirem, há outros classificadores de lixo no Universe, como `garbage-iw9ky/1` e `waste-classification-q75av-7vmzn/1`.

Sources:
- [Serverless Cloud API – Pricing](https://docs.roboflow.com/deployment/roboflow-cloud/serverless-api/model-pricing)
- [Garbage classification (Universe)](https://universe.roboflow.com/dogs-s3xm8/garbage-classification-7wc33/model/1)
- [Garbage (Universe)](https://universe.roboflow.com/suraj-prqla/garbage-iw9ky/model/1)
- [Waste Classification (Universe)](https://universe.roboflow.com/caramel/waste-classification-q75av-7vmzn)
