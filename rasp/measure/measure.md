# Avaliação do Reconhecimento: Matriz de Confusão

Este documento explica a matriz de confusão e as métricas que derivam dela,
usando como exemplo os testes de reconhecimento do EcoSorter feitos em
17/12/2026 (pasta `rasp/measure`). Os números saem do `measure.py`, que grava a
mesma saída no terminal e no arquivo `log`.

```bash
python3 measure.py               # matriz por categoria + métricas
python3 measure.py --itens       # também a matriz por item (CLIP puro)
python3 measure.py --limiar 0.7  # simula um limiar de confiança maior
```

---

## 1. O sistema avaliado

O reconhecimento tem duas etapas, e só a primeira usa IA:

1. **CLIP (IA).** O modelo compara a foto com cada frase da lista `ITENS`
   (`"a photo of a banana peel"`, `"a photo of a cable"`, …) e devolve uma
   similaridade para cada uma. Um softmax transforma as similaridades em
   probabilidades, e o item com maior probabilidade é a previsão. Se ela ficar
   abaixo do limiar (`LIMIAR = 0.50`), o resultado é `incerto`.
2. **Mapeamento (estático, sem IA).** Cada item já tem uma categoria fixa na
   própria lista: `casca de banana → orgânico`, `cabo → eletrônico`, etc.

Por isso, dá para avaliar em dois níveis:

| Nível | O que mede | Classes |
|---|---|---|
| **Item** | O CLIP sozinho | Os prompts (15 frases) |
| **Categoria** | O sistema todo (o que o ESP32 recebe) | orgânico, reciclável, eletrônico, incerto |

### Protocolo de teste

- 9 objetos, um por pasta, com **20 fotos cada** (180 fotos no total).
- Entre as fotos, o prato foi girado e a luz ligada e desligada.
- O nome da pasta é o **gabarito** (o que o objeto realmente é). O nome da
  foto é a **previsão**: `"<item> | <categoria> | <prob>%<data>.jpg"`.

| Pasta | Item real | Categoria esperada |
|---|---|---|
| banana | casca de banana | orgânico |
| maca | resto de maçã | orgânico |
| papel_amassado | papel amassado | reciclável |
| fita_adesiva | fita adesiva | reciclável |
| sacola_plastica_branca | sacola plástica | reciclável |
| pcb | placa de circuito | eletrônico |
| cabos | cabo | eletrônico |
| componentes | componente eletrônico | eletrônico |
| prato_vazio | prato vazio | incerto |

---

## 2. A matriz de confusão

A matriz de confusão é uma tabela que cruza **o que o objeto realmente é**
(linhas) com **o que o sistema previu** (colunas). Cada célula conta quantas
fotos caíram naquela combinação.

- **Diagonal principal:** acertos.
- **Fora da diagonal:** erros, e a posição diz exatamente *qual* confusão houve.

A acurácia mostra só quanto o sistema erra. A matriz mostra também com o que ele
confunde cada coisa, e é isso que indica o que corrigir.

### Matriz por categoria (resultado real)

| Real ↓ / Previsto → | orgânico | reciclável | eletrônico | incerto | total |
|---|---|---|---|---|---|
| **orgânico** | **40** | 0 | 0 | 0 | 40 |
| **reciclável** | 0 | **23** | 6 | 31 | 60 |
| **eletrônico** | 0 | 0 | **47** | 13 | 60 |
| **incerto** (prato vazio) | 0 | 0 | 0 | **20** | 20 |

**Leitura guiada:**

- **Linha "orgânico":** das 40 fotos de banana e maçã, todas foram para
  orgânico. Nenhum erro.
- **Linha "reciclável":** das 60 fotos (papel, fita, sacola), só 23 foram
  para reciclável. Outras 6 foram para eletrônico, todas da fita adesiva, e
  31 ficaram como incerto, sendo 20 delas da sacola.
- **Coluna "eletrônico":** o sistema previu eletrônico 53 vezes (47 + 6). Em 6
  delas o objeto era reciclável.
- **Coluna "orgânico":** nada além de orgânico foi previsto como orgânico.

---

## 3. VP, FP, FN e VN

Para calcular as métricas de **uma** classe, a matriz é reduzida a "essa classe
contra o resto" (*one-vs-rest*). Para cada classe existem quatro contagens:

| Sigla | Nome | Significado |
|---|---|---|
| **VP** | Verdadeiro positivo | Era da classe e foi previsto como da classe |
| **FP** | Falso positivo | **Não** era da classe, mas foi previsto como da classe |
| **FN** | Falso negativo | Era da classe, mas foi previsto como outra coisa |
| **VN** | Verdadeiro negativo | Não era e não foi previsto como da classe |

Na matriz:
- **VP** = a célula da diagonal.
- **FP** = o resto da **coluna**.
- **FN** = o resto da **linha**.
- **VN** = todo o resto da tabela.

### Exemplo guiado: classe "eletrônico"

| Real ↓ / Previsto → | eletrônico | não eletrônico |
|---|---|---|
| **eletrônico** | VP = **47** | FN = 0 + 0 + 13 = **13** |
| **não eletrônico** | FP = 0 + 6 + 0 = **6** | VN = 180 − 47 − 13 − 6 = **114** |

- Os 13 FN são PCBs, cabos e componentes que caíram em incerto.
- Os 6 FP são fotos de fita adesiva previstas como eletrônico.

---

## 4. As métricas

### Acurácia

> **Acurácia = acertos / total = soma da diagonal / total**

40 + 23 + 47 + 20 = 130, e 130 / 180 = **72,2%**.

A acurácia é fácil de entender, mas esconde onde o erro está. Ela trata igual
uma sacola que ficou parada no prato e uma fita que foi parar no compartimento
de eletrônicos, e na lixeira esses erros têm custos bem diferentes (seção 6).

### Precisão

> **Precisão = VP / (VP + FP)**
> *"Quando o sistema diz X, com que frequência é mesmo X?"*

É calculada pela **coluna**.

- Eletrônico: 47 / (47 + 6) = 47 / 53 = **88,7%**
- Reciclável: 23 / (23 + 0) = **100%**
- Orgânico: 40 / 40 = **100%**

A precisão importa quando o erro custa caro: uma precisão baixa em eletrônico
quer dizer coisas que não são eletrônicas indo para esse compartimento.

### Recall (sensibilidade)

> **Recall = VP / (VP + FN)**
> *"De tudo que era X, quanto o sistema encontrou?"*

É calculado pela **linha**.

- Eletrônico: 47 / (47 + 13) = 47 / 60 = **78,3%**
- Reciclável: 23 / (23 + 37) = 23 / 60 = **38,3%**
- Orgânico: 40 / 40 = **100%**

Reciclável tem **precisão de 100% e recall de 38%**. Quando o sistema diz
"reciclável", ele acerta sempre, mas deixa passar a maioria dos recicláveis. As
duas métricas medem coisas diferentes, e uma sozinha engana.

### F1

> **F1 = 2 · Precisão · Recall / (Precisão + Recall)**

É a média harmônica entre precisão e recall. Ela só é alta se **as duas** forem
altas.

- Eletrônico: 2 · 0,887 · 0,783 / (0,887 + 0,783) = **83,2%**
- Reciclável: 2 · 1,000 · 0,383 / (1,000 + 0,383) = **55,4%**
- Orgânico: **100%**

A média simples de 100% e 38% daria 69%. O F1 dá 55%, porque pune o
desequilíbrio entre as duas.

### Média macro

É a média simples de uma métrica entre as classes. Cada classe pesa o mesmo,
não importa quantas fotos tenha. Aqui "incerto" fica de fora, porque é a opção
de rejeição e não um compartimento.

| | orgânico | reciclável | eletrônico | **macro** |
|---|---|---|---|---|
| Precisão | 100% | 100% | 88,7% | **96,2%** |
| Recall | 100% | 38,3% | 78,3% | **72,2%** |
| F1 | 100% | 55,4% | 83,2% | **79,5%** |

---

## 5. Item × categoria: o que o mapeamento corrige

A matriz **por item** (`python3 measure.py --itens`) avalia o CLIP sozinho.
Trecho com os eletrônicos:

| Real ↓ / Previsto → | cabo | componente eletrônico | placa de circuito | incerto |
|---|---|---|---|---|
| **cabo** | **6** | 8 | 0 | 6 |
| **componente eletrônico** | 0 | **16** | 0 | 1 (+3 prato vazio) |
| **placa de circuito** | 0 | 12 | **5** | 3 |

Por item, a precisão de "componente eletrônico" é **16 / 42 = 38%**: o CLIP usa
esse prompt para quase qualquer coisa eletrônica. A placa de circuito tem recall
de só **5 / 20 = 25%**.

Mas cabo, componente e placa estão **todos na categoria eletrônico**. Quando o
CLIP confunde um com o outro, o mapeamento estático transforma o erro em acerto:

```
acurácia por item (CLIP):      110/180 = 61.1%
acurácia por categoria:        130/180 = 72.2%
erros do CLIP absorvidos:      20 de 70 = 28.6%
  placa de circuito -> componente eletrônico: 12
  cabo -> componente eletrônico: 8
```

**Conclusão:** agrupar vários prompts parecidos numa mesma categoria deixa o
sistema tolerante às confusões dentro da classe. O CLIP não precisa saber se é
um cabo ou uma placa, só que é eletrônico. Os erros que sobram, como fita
virando componente ou sacola virando prato vazio, cruzam categorias, e esses o
mapeamento não corrige.

---

## 6. A classe "incerto" e os dois tipos de erro

Na lixeira, um erro pode ter duas consequências bem diferentes:

| Tipo | O que acontece | Gravidade |
|---|---|---|
| **Rejeição** (previsto incerto) | O item fica no prato e nada se move | Baixa: incomoda, mas não contamina nada |
| **Compartimento errado** | O item é despejado no lugar errado | Alta: contamina o compartimento |
| **Disparo falso** (prato vazio → categoria) | Os motores giram sem nada no prato | Média |

Por isso o `measure.py` separa esses casos:

```
itens reais: 160 fotos
  compartimento certo:       110 = 68.8%
  rejeição (incerto):         44 = 27.5%
  COMPARTIMENTO ERRADO:        6 = 3.8%
  acerto quando aciona:     94.8%  (descartando as rejeições)
prato vazio: 20 fotos
  DISPARO FALSO:               0 = 0.0%
```

"Acerto quando aciona" é a precisão do sistema considerando só as vezes em que
os motores se movem: 110 / (110 + 6) = **94,8%**.

### O limiar e a troca entre os dois erros

O limiar de confiança decide quando o sistema prefere dizer "incerto". Com um
limiar mais alto, ele rejeita mais e erra menos de compartimento:

| Limiar | Compartimento certo | Rejeição | Compartimento errado | Acerto quando aciona |
|---|---|---|---|---|
| 50% (atual) | 68,8% | 27,5% | 3,8% | 94,8% |
| 70% (simulado) | 40,6% | 58,8% | 0,6% | 98,5% |

Subir para 70% elimina quase todos os erros graves, mas mais da metade dos itens
passa a ficar parada no prato. Para este conjunto de testes, **50% é um
equilíbrio melhor**.

Só dá para simular limiares **acima** do usado na captura: as fotos salvas como
"incerto" não guardam qual item foi o mais provável.

---

## 7. Caso: sacola plástica branca

Linha da sacola na matriz por item:

| Previsto | prato vazio | incerto | sacola plástica |
|---|---|---|---|
| Fotos | 14 | 6 | **0** |

**Recall de 0%, mas nenhum compartimento errado.** Todas as fotos caíram na
categoria incerto. Olhando as imagens, a causa é a montagem: **sacola branca
sobre prato de isopor branco**. Quando a sacola fica na borda, o CLIP vê
principalmente o prato com os parafusos e diz "prato vazio" com até 92% de
confiança. Quando ela fica no centro, a confiança cai para menos de 50%.

Esse caso mostra por que é preciso olhar a matriz e não só a acurácia geral: a
matriz aponta **com o que** a sacola é confundida, e isso indica a solução
(contraste com o fundo) em vez de "trocar o modelo".

---

## 8. Limitações da avaliação

- **Nem todos os prompts foram testados.** Garrafa plástica, garrafa de vidro,
  papel de bala, celular e resto de comida não têm fotos. Eles aparecem como
  colunas (podem ser previstos), mas não têm linhas. O **recall** dos itens
  testados vale. A **precisão** é parcial, porque um item não testado poderia
  ser confundido com outra classe e reduzir a precisão dela.
- **Um objeto por item.** As fotos variam rotação e iluminação, mas sempre do
  mesmo objeto (uma banana, uma PCB). O resultado vale para essa montagem, sem
  garantia de que se generalize para outros objetos do mesmo tipo.
- **Avaliação por foto, não por descarte.** O `rec.py` só aciona os motores
  depois de **4 classificações iguais seguidas**, o que reduz bastante o erro
  real por descarte em relação ao erro por foto medido aqui.
- **Fundo único.** Todas as fotos usam o mesmo prato branco, o que prejudica
  objetos brancos (seção 7).
