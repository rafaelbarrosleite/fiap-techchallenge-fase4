# Plano de implementação — Tech Challenge Fase 4

Monitoramento multimodal de pacientes: análise de vídeo, áudio e texto, detecção de anomalias e alertas à equipe médica, com serviços Azure.

Fonte oficial: [`references/IADT - Fase 4 - Tech challenge.pdf`](<references/IADT - Fase 4 - Tech challenge.pdf>). O Tech Challenge vale 90% da nota das disciplinas da fase.

---

## 1. Leitura do desafio

### 1.1 O que o hospital quer

Depois de exames (Fase 1), otimização e textos (Fase 2) e do assistente médico (Fase 3), o hospital quer **monitorar continuamente os pacientes com dados multimodais** (áudio, vídeo e texto) para identificar sinais precoces de risco. O sistema passa a:

- analisar vídeos de cirurgias ou sessões de fisioterapia para identificar padrões anômalos;
- processar gravações de voz de pacientes em consultas, detectando sintomas ligados à fala (fadiga, disartria);
- detectar anomalias em sinais vitais, prescrições e evolução clínica, alertando a equipe em tempo real;
- integrar tudo com serviços gerenciados em nuvem, como Azure Cognitive Services.

Objetivos declarados: análise e **fusão** de texto, áudio e vídeo; uso de **serviços em nuvem**; detecção de anomalias **em tempo real** para monitoramento preventivo.

### 1.2 Requisitos obrigatórios (texto do PDF → interpretação)

| ID | Requisito oficial | Interpretação prática |
|---|---|---|
| R1 | Processar vídeos clínicos (fisioterapia ou cirurgias gravadas) | Pipeline que lê um vídeo, gera vídeo anotado e métricas por frame |
| R1.1 | Detectar movimentos ou eventos fora do padrão, "utilizando modelos como" OpenPose (postura) | Estimativa de pose e regras/estatística sobre ângulos, amplitude, simetria e ritmo |
| R1.2 | "utilizando modelos como" YOLOv8 (objetos e áreas críticas) | YOLOv8 para pessoas e objetos na cena e para zonas críticas (por exemplo, paciente fora da área segura) |
| R1.3 | Gerar relatórios automáticos indicando desvios ou falhas no procedimento | Relatório por vídeo (MD/JSON) com momento, tipo e gravidade de cada desvio |
| R2 | Processar áudios de consultas médicas | Entrada `.wav` (ou áudio extraído de vídeo, como na aula 04) |
| R2.1 | Detectar alterações vocais indicativas de condições médicas (cansaço, dificuldade respiratória) | Análise acústica local: pausas, taxa de fala, tom, energia, respirações audíveis |
| R2.2 | **Utilizar Azure Speech to Text** para transcrever e analisar | Transcrição PT-BR pela Azure, com tempos por palavra para medir ritmo e pausas |
| R2.3 | **Identificar termos críticos e sentimentos com Azure Text Analytics** | Azure AI Language: sentimento, frases-chave, entidades; lista própria de termos críticos |
| R3.1 | Anomalias em séries temporais de sinais vitais (batimentos, pressão, oxigenação) | Detector sobre dados do PhysioNet, com janelas deslizantes |
| R3.2 | Anomalias na evolução de prescrições (alterações inesperadas no tratamento) | Regras e estatística sobre histórico sintético de prescrições (salto de dose, troca abrupta, duplicidade) |
| R3.3 | Anomalias nos padrões de movimentação do paciente durante a internação | Série de atividade derivada da pose/YOLO (imobilidade prolongada, agitação, saída do leito) |
| R3.4 | Gerar alertas automáticos para a equipe médica | Motor de alertas com gravidade, origem, evidência e registro em log |
| R4 | Fusão dos tipos de dado (objetivo) | Risco consolidado por paciente, combinando vídeo, áudio, texto e sinais |
| R5 | Tempo real (objetivo) | Simulação de streaming: os dados são reproduzidos no tempo e os alertas aparecem conforme chegam |

### 1.3 Entregáveis

| ID | Entregável | Observação |
|---|---|---|
| E1 | Repositório Git com o código-fonte completo | Pacote em `src/`, testes, README |
| E2 | Relatório técnico: descrição do fluxo multimodal | Diagrama Mermaid e explicação das etapas |
| E3 | Relatório técnico: modelos aplicados em cada tipo de dado | Tabela modelo × dado × justificativa |
| E4 | Relatório técnico: resultados e exemplos de anomalias detectadas | Figuras, trechos de relatório e alertas reais das execuções |
| E5 | Vídeo de até 15 min (YouTube ou Vimeo, público ou não listado) | Exemplo de áudio e vídeo; detecção e resposta a anomalias; integração Azure; fluxo final do alerta |

### 1.4 Pontos de atenção encontrados no PDF

1. **Azure é obrigatório.** As aulas desta fase são de AWS (S3, Textract, Comprehend via `boto3`), mas o enunciado manda usar Azure Speech to Text e Azure Text Analytics, e o vídeo precisa mostrar a integração. A disciplina "Desenvolvimento de ML na cloud" já apresentou o Azure Speech-to-Text e o Azure AI Language (aula 1) e a criação da conta Azure (aula 2), sem código de SDK. Decisão: seguir o enunciado à risca com Azure, mantendo a estrutura das aulas de Comprehend (sentimento, entidades, frases-chave).
2. **OpenPose e YOLOv8 são os modelos citados e serão os usados.** Não estão nas aulas (a aula 03 ensina MediaPipe Pose), mas a regra do projeto é seguir exatamente o enunciado. O OpenPose completo exige compilar com Caffe; a saída é carregar os pesos oficiais do OpenPose pelo módulo DNN do OpenCV, que roda no Mac sem compilação.
3. **Não há dados clínicos fornecidos.** Vídeo e áudio precisam ser públicos ou gravados por nós. Sinais vitais vêm do PhysioNet. Prescrições e movimentação na internação serão sintéticas.
4. **"Tempo real"** aparece no desafio e nos objetivos. Precisa ficar visível na demo, ainda que simulado.
5. **"Fusão"** está nos objetivos, mas não nas entregas técnicas. Tratar como obrigatório.
6. **AudioSet** é sugerido, mas é um dataset de eventos sonoros em geral (tosse, respiração), não de consultas. Uso opcional.
7. Não há prazo nem tamanho de grupo no PDF. Confirmar no portal.

---

## 2. O que as aulas ensinam e como entra no projeto

| Aula | Conteúdo | Uso no projeto |
|---|---|---|
| Vídeo 01 | OpenCV, Haar Cascade, `face_recognition` | Leitura e escrita de vídeo com OpenCV no mesmo formato dos scripts |
| Vídeo 02 | DeepFace, emoções em vídeo | Opcional: expressão de dor ou desconforto durante o exercício |
| Vídeo 03 | **MediaPipe Pose**, keypoints, contagem de movimento | Mesma lógica de keypoints e contagem, aplicada aos pontos do OpenPose (R1.1) |
| Áudio 04 | MoviePy e `SpeechRecognition` | Extração de áudio do vídeo; transcrição local como alternativa sem nuvem |
| Texto 05 | TF-IDF + Naive Bayes, LDA | Opcional: classificar falas da consulta por tema |
| Texto 06 | `transformers`, sumarização | Opcional: resumo da consulta no relatório |
| AWS 01 a 03 | S3, Textract, Comprehend (`detect_sentiment`, `detect_entities`, `detect_key_phrases`) | Mesmas três análises, feitas com Azure AI Language |
| ML na cloud 1 | Serviços cognitivos: Azure Speech-to-Text e Azure AI Language (conceitual) | Base conceitual dos dois serviços exigidos (R2.2, R2.3) |
| ML na cloud 2 e 3 | Criação da conta Azure, Azure ML Studio, AutoML | Criação da conta; Azure ML não é exigido pelo enunciado |

---

## 3. Lições das fases anteriores aplicadas

- Estrutura `src/` + `pyproject.toml` + `uv.lock` + `pytest`, CLIs em `[project.scripts]`.
- **Provider fake determinístico** para rodar tudo sem credenciais e nos testes; provider Azure real ligado por `.env`.
- Poucos comandos estáveis (a Fase 2 inchou com dezenas de CLIs).
- Missões numeradas, matriz de rastreabilidade requisito → código → teste → evidência.
- Relatório em Markdown com export para PDF; Streamlit para a demonstração.
- Respostas reais da Azure gravadas em `artifacts/` para que a banca veja a integração sem precisar de chave.
- Aviso de uso acadêmico: dados fictícios ou públicos, sem valor clínico.

---

## 4. Decisões técnicas propostas

### 4.1 Cenário

Um paciente internado em reabilitação: sessão de **fisioterapia** filmada, **consulta** gravada em PT-BR, **sinais vitais** monitorados e **prescrições** registradas. Fisioterapia foi escolhida em vez de cirurgia porque a pose funciona bem em exercícios e produz desvios mensuráveis.

### 4.2 Vídeo

| Item | Proposta | Alternativa |
|---|---|---|
| Postura | **OpenPose** (pesos oficiais da CMU, modelo COCO de 18 pontos, via `cv2.dnn`). O servidor da CMU estava fora do ar em 01/12/2026; os pesos vêm de um espelho no Hugging Face, com SHA-256 conferido contra um segundo espelho | MediaPipe Pose (aula 03) só como comparação ou plano B, se o OpenPose ficar lento demais na CPU |
| Objetos e áreas críticas | **YOLOv8n** (`ultralytics`), pesos COCO | — |
| Desvios | Ângulos articulares, amplitude, assimetria esquerda/direita, ritmo das repetições, inclinação do tronco; comparação com uma execução de referência | Isolation Forest sobre as mesmas medidas |
| Dados | Vídeos gravados por nós: 3 exercícios, execuções corretas e com erros propositais ([`protocolo_coleta.md`](protocolo_coleta.md)) | Vídeo público de exercício, se a licença permitir |

Saídas: vídeo anotado, série temporal de medidas (CSV) e relatório de desvios.

Definido na M2: regras com limites em `configs/video.yaml`, absolutos ou relativos a uma execução de referência; 10 quadros analisados por segundo; queda detectada pelo esqueleto ou pela caixa do YOLO, porque o OpenPose perde pessoas deitadas. Os limites foram testados só com esqueletos simulados e serão calibrados com os clipes gravados. O Isolation Forest não entrou no vídeo: com 10 clipes não há dados para treiná-lo.

### 4.3 Áudio e texto

| Item | Proposta |
|---|---|
| Transcrição | **Azure Speech to Text** (`azure-cognitiveservices-speech`), `pt-BR`, com tempos por palavra |
| Texto | **Azure AI Language / Text Analytics** (`azure-ai-textanalytics`): sentimento, frases-chave, entidades |
| Termos críticos | Dicionário próprio (falta de ar, dor no peito, tontura, cansaço…) aplicado à transcrição e às frases-chave, mais **Text Analytics for Health** (suporta português, tag `pt`) para sintomas, medicamentos e dosagens |
| Alterações vocais | `librosa`: proporção e duração de pausas, taxa de fala (com os tempos da Azure), tom médio e variação, energia. Comparação com uma gravação de referência do mesmo falante |
| Dados | Consultas encenadas e gravadas por nós: fala normal e fala com cansaço ou falta de ar |

Limitação a declarar no relatório: indicadores acústicos são heurísticos e não diagnosticam.

Definido na M3: as pausas, as respirações e o nível são medidos no próprio áudio; da transcrição vem só a contagem de palavras, então as medidas não dependem da precisão dos tempos da Azure. Cada alteração vocal exige pelo menos dois indicadores. A fala com falta de ar também pode ser marcada como cansada, porque é mais lenta e tem pausas maiores. Os limites foram ajustados com as quatro gravações do protocolo (17/12/2026), de uma única pessoa; por isso, acertar nessas gravações não mede o desempenho em outras vozes. A calibração mostrou que sílabas roucas no fim das frases eram confundidas com respiração, e que "falta de ar" precisa exigir respiração audível. O volume quase não mudou entre as gravações, provavelmente pelo ganho automático do celular. Não há separação de falantes: as medidas incluem a fala do médico, e os termos críticos não identificam quem falou (só descartam perguntas e negações). A Microsoft anunciou o fim da análise de sentimento e das frases-chave no Azure Language para 31/03/2029, depois da entrega.

### 4.4 Detecção de anomalias

| Fonte | Dados | Técnica |
|---|---|---|
| Sinais vitais | PhysioNet: **MIMIC-III Waveform Matched Subset**, registros numéricos (1 amostra/min) com FC, PA sistólica/diastólica/média, SpO2 e FR; 7 pacientes de 26 h a 55 h (os 7 de 16 candidatos com 80% ou mais de cobertura). Escolhido na M1: o BIDMC não tem pressão arterial | Limites clínicos, z-score em janela móvel e Isolation Forest |
| Prescrições | Histórico sintético com catálogo de 14 medicamentos e anomalias rotuladas | Regras: salto de dose, dose acima do limite, suspensão abrupta, duplicidade terapêutica |
| Movimentação | Série de atividade derivada do vídeo e série sintética de internação | Imobilidade prolongada, agitação, saída da área do leito |

Definido na M4:

- Zeros e valores implausíveis do MIMIC são tratados como falha de sensor, e 30 min sem leitura geram um evento próprio.
- O z-score usa mediana e intervalo interquartil das 4 h anteriores. O Isolation Forest recebe os z-scores, é treinado sem o paciente avaliado e só gera evento quando nenhum outro método alertou. A contaminação de 2% foi escolhida entre 0,5% e 4% na mesma avaliação relatada; os demais limites foram fixados antes dela.
- Como os sinais reais não têm gabarito, o recall é medido com alterações artificiais sobre eles; nos dados originais relatamos só alertas por paciente-dia. A precisão não é medida.
- Prescrições e movimentação são avaliadas em 700 internações geradas com outras sementes. O acerto de 100% é esperado, porque gerador e regras partem das mesmas definições; não indica desempenho real.
- A movimentação vem só da série sintética. Os eventos do vídeo entram na fusão (M5), no mesmo formato.

Tudo local com scikit-learn. O Azure Anomaly Detector não entra: a Microsoft marcou a desativação para 1º de outubro de 2026 e já não permitia criar recursos novos desde 2023. O enunciado não exige Azure nesta parte.

### 4.5 Fusão e alertas

- Cada modalidade publica **eventos** em um formato único: paciente, horário, origem, tipo, gravidade, evidência.
- A fusão calcula um **risco por paciente** em janela de tempo. Eventos de modalidades diferentes no mesmo intervalo elevam a gravidade (por exemplo, "falta de ar" na consulta, SpO2 em queda e interrupção do exercício).
- O motor de alertas gera o alerta para a equipe com a justificativa e grava em `logs/alertas.jsonl`.
- "Tempo real": um reprodutor emite os dados no ritmo original (ou acelerado) e o painel atualiza.

Definido na M5:

- Só fontes diferentes se somam: vários sintomas da mesma consulta contam uma vez. A prescrição pesa metade, por ser possível causa e não sinal de piora.
- Nada do futuro entra na decisão: durante a simulação, um evento aparece com a gravidade e o valor conhecidos naquele minuto. Há teste para isso.
- Na primeira versão havia 27 alertas críticos; a maioria vinha da mesma prescrição somada a qualquer outra alteração. Com peso menor para a prescrição e limite crítico equivalente a duas fontes graves, ficaram 9. O ajuste foi feito lendo esses mesmos alertas, sem gabarito clínico.
- As gravações são encenadas e ligadas a pacientes do MIMIC em horários escolhidos para demonstrar a fusão. Ela prova que o fluxo funciona, não que a combinação ocorreria nesses pacientes.
- O vídeo e o áudio são analisados sobre o arquivo completo e entram na simulação quando a gravação termina.
- O envio à equipe é simulado (terminal, registro e painel).

### 4.6 Interface de demonstração

Streamlit com abas: Vídeo, Áudio, Sinais e prescrições, Painel de alertas (tempo real) e Relatório do paciente. A equipe pode reconhecer um alerta, o que cobre a "resposta a anomalias" pedida no vídeo.

Definido na M6:

- O painel usa o mesmo monitor da linha de comando; a lógica da sessão fica em `app/live.py`, testada sem interface.
- "Ao vivo" é a reprodução da internação, com relógio simulado. A página de alertas e o relatório do paciente só mostram o que já seria conhecido naquele instante; a página de sinais mostra a internação inteira.
- Os pontos de partida são os alertas críticos, calculados antes só para facilitar a demonstração.
- Vídeo e áudio são analisados antes, pela linha de comando. O painel não chama a Azure.
- O acesso é só local, porque há voz e imagem de pessoas. Não há login.

### 4.7 Avaliação

- Vídeo: execuções corretas × incorretas rotuladas por nós; acerto por tipo de desvio.
- Áudio: taxa de erro da transcrição em trechos com texto conhecido; indicadores acústicos nas gravações normais × alteradas.
- Sinais vitais: anomalias injetadas com posição conhecida; precisão, recall e atraso de detecção.
- Fusão: casos de ponta a ponta com o alerta esperado.

Definido na M7:

- Transcrição da Azure: 4,4% de palavras erradas em quatro gravações de uma pessoa.
- Termos críticos: o detector acertava tudo nas gravações e errava muito em frases novas. Na primeira versão, o conjunto de ajuste deu precisão de 58% e recall de 51%, e o de teste, 56% e 44%. Depois da melhoria, feita só com os erros do conjunto de ajuste, o de teste foi a 70% e 50%. Os erros do teste não foram corrigidos, para a medida continuar válida; a maioria são queixas ditas de outro jeito.
- As duas listas de frases foram escritas pela mesma equipe que fez o detector, então a medida ainda tende ao otimismo.
- Alertas: nos casos de ponta a ponta, de 80% a 95% geraram o crítico esperado; as perdas vêm da detecção dos sinais. Nenhum dos 420 controles gerou crítico.
- Vídeo: só a marcha correta está medida, e a área de caminhada foi ajustada com esse mesmo vídeo. A avaliação se completa sozinha quando os outros nove forem analisados.

---

## 5. Estrutura proposta do repositório

```text
fiap-techchallenge-fase4/
├── README.md
├── pyproject.toml / uv.lock / .env.example
├── configs/                     # limiares, zonas críticas, termos críticos
├── data/
│   ├── raw/                     # (gitignore) PhysioNet, vídeos e áudios originais
│   ├── samples/                 # amostras curtas versionadas para a demo
│   └── synthetic/               # prescrições e movimentação
├── src/monitoramento/
│   ├── data/                    # downloads verificados, sinais vitais, sintéticos
│   ├── video/                   # pose, YOLO, desvios, relatório
│   ├── audio/                   # extração, acústica
│   ├── cloud/                   # providers: azure, fake
│   ├── text/                    # termos críticos, sentimento
│   ├── anomaly/                 # sinais vitais, prescrições, movimentação
│   ├── fusion/                  # eventos, risco, alertas
│   ├── stream/                  # reprodutor em tempo real
│   └── app/                     # CLI e Streamlit
├── scripts/                     # build_report_pdf.py
├── tests/
├── artifacts/                   # vídeos anotados, respostas da Azure, métricas, figuras
├── logs/
└── docs/
    ├── references/              # PDF oficial
    ├── plano_implementacao.md   # este arquivo
    ├── matriz_rastreabilidade.md
    └── relatorio_tecnico.md     # + export PDF
```

Comandos previstos:

```bash
uv run prepare-data          # baixa pesos e PhysioNet (com SHA-256) e gera os sintéticos
uv run analyze-video <arquivo>
uv run analyze-audio <arquivo> [--provider azure|fake]
uv run detect-anomalies
uv run monitor               # fluxo completo em tempo real simulado
uv run streamlit run src/monitoramento/app/ui.py
uv run pytest
```

---

## 6. Plano de execução por missões

| Missão | Entrega | Requisitos |
|---|---|---|
| M0 | Esqueleto do repositório, `uv`, testes, `.env.example`, PDF de referência, primeiro commit | E1 |
| M1 | Dados: PhysioNet, sintéticos de prescrição e movimentação, gravação dos vídeos e áudios | — |
| M2 | Vídeo: pose, YOLOv8, vídeo anotado, desvios e relatório | R1 |
| M3 | Áudio: Azure Speech to Text, Azure Language, termos críticos, indicadores acústicos, provider fake | R2 |
| M4 | Anomalias: sinais vitais, prescrições, movimentação | R3.1 a R3.3 |
| M5 | Fusão, motor de alertas e streaming simulado | R3.4, R4, R5 |
| M6 | Streamlit | E5 |
| M7 | Avaliação e figuras | E4 |
| M8 | Relatório técnico (MD + PDF), matriz de rastreabilidade, README final | E2 a E4 |
| M9 | Vídeo de demonstração e entrega | E5 |

Cronograma: a definir quando o prazo for confirmado.

---

## 7. Riscos e mitigação

| Risco | Mitigação |
|---|---|
| Sem assinatura Azure ou chave indisponível no dia da gravação | Provider fake e respostas reais salvas em `artifacts/`; criar os recursos logo na M0 |
| Cota gratuita da Azure esgotar | Cache das respostas por hash do arquivo; áudios curtos |
| Vídeos gravados com pose ruim (ângulo, roupa, luz) | Gravar de corpo inteiro, câmera fixa; testar na M1 antes de gravar tudo |
| Indicadores vocais pouco discriminantes | Comparar sempre com a referência do mesmo falante; declarar a limitação |
| OpenPose lento na CPU (poucos frames por segundo) | Reduzir a resolução de entrada e processar 1 a cada N frames; vídeos curtos |
| Servidor da CMU com os pesos do OpenPose fora do ar | Usar um espelho conhecido e registrar o hash do arquivo |
| OpenCV 5 não lê modelos Caffe (formato dos pesos do OpenPose) | `opencv-python` fixado na série 4 (4.14), que mantém `cv2.dnn.readNetFromCaffe` |
| Escopo inchar | Itens marcados como opcionais só entram depois da M8 |

---

## 8. Pontos a confirmar

1. Conta Azure: ainda não existe (30/11/2026). Criar a conta e os recursos Speech e Language antes da M3.
2. Prazo de entrega e se o trabalho é individual.
3. Quem grava os vídeos de fisioterapia e os áudios de consulta.
