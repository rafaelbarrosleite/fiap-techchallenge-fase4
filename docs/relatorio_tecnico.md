# Relatório Técnico — Tech Challenge Fase 4
## Monitoramento multimodal de pacientes com vídeo, áudio, texto e sinais vitais

**Autor:** Rafael de Barros Leite

**Repositório:** https://github.com/rafaelbarrosleite/fiap-techchallenge-fase4

**Vídeo de demonstração:** a publicar

> Projeto acadêmico, sem valor clínico. Os sinais vitais são de pacientes reais e anônimos do MIMIC-III. Prescrições e movimentação são sintéticas. As consultas e a fisioterapia foram encenadas.

> **Versão parcial.** A parte de vídeo foi medida com uma só gravação, a da marcha correta. Faltam nove, entre elas todas as que têm erros de execução. As seções afetadas estão marcadas com "pendente".

---

## 1. O problema

Nas fases anteriores, o hospital automatizou a análise de exames, otimizou modelos e ganhou um assistente para os médicos. Agora quer **monitorar os pacientes de forma contínua**, com dados de vários tipos, para perceber cedo os sinais de risco. O enunciado pede:

- analisar vídeos de fisioterapia ou cirurgia e relatar desvios;
- analisar a voz e a fala dos pacientes em consultas, com serviços da Azure;
- detectar anomalias em sinais vitais, prescrições e movimentação;
- juntar tudo e alertar a equipe médica em tempo real.

Escolhi **fisioterapia** em vez de cirurgia porque a postura é bem visível nos exercícios e os erros podem ser medidos em ângulos e distâncias.

## 2. Fluxo multimodal

```mermaid
flowchart TB
    V[Vídeo de<br/>fisioterapia] --> V1[OpenPose: postura<br/>YOLOv8: pessoas e objetos]
    V1 --> V2[Regras de<br/>desvio]
    A[Áudio da<br/>consulta] --> A1[Azure<br/>Speech to Text]
    A --> A2[Análise acústica<br/>da voz]
    A1 --> A3[Azure Text Analytics<br/>+ termos críticos]
    S[Sinais vitais] --> S1[Limites, desvio do<br/>paciente, Isolation Forest]
    P[Prescrições] --> P1[Regras]
    M[Movimentação] --> M1[Regras]
    V2 --> E[(Eventos em<br/>formato único)]
    A2 --> E
    A3 --> E
    S1 --> E
    P1 --> E
    M1 --> E
    E --> F[Fusão: risco<br/>por paciente]
    F --> AL[Motor de<br/>alertas]
    AL --> EQ[Painel da equipe<br/>resposta e repasse]
    AL --> LG[(Registro de<br/>auditoria)]
```

1. **Entrada.** Cada tipo de dado tem o próprio analisador.
2. **Eventos.** Todos produzem o mesmo formato: paciente, origem, tipo, gravidade, início, fim, horário da detecção e evidência. É isso que permite juntar um vídeo, uma frase e uma curva de oxigenação.
3. **Fusão.** O risco do paciente soma as fontes com evento recente. Certas combinações valem mais que a soma.
4. **Alerta.** A equipe recebe um aviso com evidências, conduta sugerida e destinatários. A resposta fica registrada.

| Camada | Tecnologia | Onde no código |
|---|---|---|
| Vídeo | OpenCV, OpenPose, YOLOv8 | `src/monitoramento/video/` |
| Áudio e voz | librosa | `src/monitoramento/audio/` |
| Nuvem | Azure Speech to Text, Azure Text Analytics | `src/monitoramento/cloud/` |
| Termos críticos | Regras próprias | `src/monitoramento/text/` |
| Anomalias | pandas, scikit-learn | `src/monitoramento/anomaly/` |
| Fusão e alertas | Regras configuráveis | `src/monitoramento/fusion/` |
| Tempo real | Reprodutor minuto a minuto | `src/monitoramento/stream/` |
| Interface | Streamlit e linha de comando | `src/monitoramento/app/` |

Limites, pesos e listas ficam em `configs/`, fora do código. O projeto tem mais de 160 testes automatizados, que rodam sem credenciais da Azure.

## 3. Dados

| Dado | Origem | Quantidade |
|---|---|---|
| Sinais vitais | MIMIC-III Waveform Matched Subset (PhysioNet): frequência cardíaca, pressão, oxigenação e frequência respiratória, uma leitura por minuto | 7 pacientes, de 26 h a 55 h |
| Prescrições | Sintéticas, com catálogo de 14 medicamentos | Os mesmos 7 pacientes |
| Movimentação | Sintética, a cada 10 minutos | Os mesmos 7 pacientes |
| Consultas | Encenadas e gravadas em português | 4 gravações |
| Fisioterapia | Encenada e gravada | 1 de 10 gravações |

Não há um conjunto público que junte esses dados para os mesmos pacientes. Por isso, as gravações encenadas foram **ligadas** a pacientes do MIMIC em horários escolhidos para a demonstração. Essa ligação prova que o fluxo funciona, não que a combinação ocorreu de verdade.

As consultas seguem um desenho simples: dois textos, um sem queixas e outro com queixas, cada um lido com voz normal e com voz alterada. Assim dá para separar **o que** foi dito de **como** foi dito.

## 4. Modelos aplicados em cada tipo de dado

| Dado | Modelo ou técnica | O que detecta | Por que foi escolhido |
|---|---|---|---|
| Vídeo, postura | **OpenPose** (COCO, 18 pontos), com os pesos oficiais no módulo DNN do OpenCV | Amplitude reduzida, tronco inclinado, assimetria, queda | Citado no enunciado; assim roda sem compilar o Caffe |
| Vídeo, objetos | **YOLOv8n** (COCO) | Obstáculo na área de caminhada, saída da área, queda | Citado no enunciado; leve para rodar sem placa de vídeo |
| Áudio, transcrição | **Azure Speech to Text**, `pt-BR` | Texto com horário de cada palavra | Exigido |
| Texto | **Azure Text Analytics** | Sentimento, frases-chave, entidades e termos de saúde | Exigido |
| Texto, termos críticos | Lista própria com regras de negação, pergunta e hipótese | Falta de ar, dor no peito, desmaio e mais sete | A equipe controla o que é crítico |
| Voz | Medidas acústicas com librosa | Cansaço e falta de ar na fala | A Azure transcreve, mas não mede pausas nem respiração |
| Sinais vitais | Limites clínicos, desvio robusto (mediana e quartis das 4 h anteriores) e **Isolation Forest** | Valores perigosos, mudanças para aquele paciente, combinações incomuns | Cada método cobre falhas do outro |
| Prescrições | Regras sobre a evolução | Salto de dose, dose acima do limite, suspensão abrupta, duplicidade | São erros bem definidos e fáceis de explicar |
| Movimentação | Regras com horário | Imobilidade, agitação noturna, saída do leito | Idem |

### 4.1 Vídeo

O sistema analisa 10 quadros por segundo. Dos pontos do corpo saem a flexão do joelho, a elevação dos braços e a inclinação do tronco. Cada repetição é comparada com limites fixos ou com uma execução correta da mesma pessoa. A queda usa o esqueleto e também o formato da pessoa no YOLO, porque o OpenPose perde quem está deitado.

Cada vídeo gera uma versão anotada, uma tabela de medidas e um **relatório automático** com momento, tipo e gravidade de cada desvio.

### 4.2 Áudio e texto

1. A gravação é convertida e enviada ao **Speech to Text**.
2. O texto passa pelo **Text Analytics**, que devolve sentimento, frases-chave, entidades e termos de saúde.
3. A lista própria procura termos críticos. Ela descarta negações ("não tive febre"), perguntas do médico sem confirmação e hipóteses ("se tiver febre, me avise").
4. A voz é medida no próprio áudio: ritmo, pausas, respirações audíveis e variação do tom. Cada alteração exige pelo menos dois indicadores e, se possível, é comparada com a voz normal da mesma pessoa.

As respostas da Azure ficam salvas em `artifacts/audio/`, então dá para conferir a integração sem ter as chaves. O registro do texto no serviço é desligado nas chamadas, por ser dado de saúde. As chaves ficam só no arquivo `.env`, fora do repositório.

### 4.3 Anomalias

Todos os detectores olham **só para o passado**, como num monitoramento real. Valores zerados ou impossíveis contam como falha de sensor. Uma alteração precisa durar pelo menos 3 minutos para gerar evento.

O Isolation Forest é treinado com os outros pacientes e só avisa quando nenhum método mais simples avisou. Assim, a equipe recebe primeiro a explicação mais clara.

### 4.4 Fusão e alertas

- Cada fonte conta uma vez, com o seu evento mais grave. Cinco sintomas na mesma consulta não viram cinco fontes.
- A prescrição vale metade, porque é uma possível causa e não um sinal de piora.
- Cinco combinações têm regra própria, como falta de ar na consulta com oxigenação em queda, ou dose errada com pressão baixa.
- O mesmo motivo não gera novo alerta por um período de 2 a 4 horas, a menos que se agrave.
- Um alerta crítico sem resposta em 10 minutos é repassado ao médico de plantão.

## 5. Resultados

Todos os números desta seção saem de `uv run evaluate`, `uv run detect-anomalies` e `uv run monitor`. O detalhe está em [`artifacts/avaliacao/relatorio.md`](../artifacts/avaliacao/relatorio.md).

### 5.1 Vídeo (pendente)

| Medida | Resultado |
|---|---|
| Gravações analisadas | 1 de 10 |
| Com o resultado esperado | 1 de 1 (marcha correta, nenhum desvio) |
| Quadros com a postura medida | 88% |
| Acerto na detecção de desvios | Ainda não medido: faltam as gravações com erro |

A área de caminhada foi ajustada com esse mesmo vídeo. Na primeira tentativa, as cadeiras da sala foram apontadas como obstáculo, o que mostrou a necessidade de calibrar a área para cada câmera. As regras de desvio passaram nos testes com esqueletos simulados, mas isso não substitui vídeos reais.

### 5.2 Áudio e texto

| Gravação | Erro de transcrição | Voz: esperado | Voz: obtido | Termos críticos | Sentimento negativo |
|---|---|---|---|---|---|
| A, voz normal | 2,6% | nada | nada | nenhum, como esperado | 13% |
| A, voz cansada | 5,1% | cansaço | cansaço | nenhum, como esperado | 12% |
| B, voz normal | 4,3% | nada | nada | 5 de 5 | 79% |
| B, voz com falta de ar | 5,4% | falta de ar | falta de ar e cansaço | 5 de 5 | 75% |

A Azure errou **4,4%** das palavras no total. O sentimento acompanhou o texto, e a análise da voz acompanhou o jeito de falar.

![Medidas da voz nas quatro gravações](../artifacts/avaliacao/voz.png)

São gravações de uma pessoa só, as mesmas usadas para ajustar os limites. O resultado mostra que o método separa esses casos, não como se sairia com outras vozes.

**Termos críticos em frases novas.** Para uma medida mais dura, escrevi 116 frases em dois conjuntos. Usei os erros do primeiro para melhorar o detector e medi no segundo, sem ajustar nada depois.

| Conjunto de teste (56 frases) | Precisão | Recall |
|---|---|---|
| Primeira versão | 56% | 44% |
| Versão final | 70% | 50% |

O detector acertou 11 das 13 queixas diretas, como "sinto falta de ar deitado", e só 3 das 15 ditas de outro jeito, como "está difícil puxar o ar". É o ponto mais fraco do sistema.

### 5.3 Sinais vitais, prescrições e movimentação

Os sinais reais não têm gabarito. Por isso, apliquei alterações artificiais em 105 momentos calmos para cada tipo:

![Alterações encontradas nos sinais vitais](../artifacts/avaliacao/sinais.png)

Usar só limites clínicos deixaria passar a maioria das mudanças de frequência cardíaca, porque um paciente pode piorar muito sem sair da faixa "normal". O atraso mediano foi de 9 a 12 minutos. Nos dados originais, o sistema gera 9 eventos por paciente por dia; sem gabarito, não dá para dizer quantos são falsos.

Em prescrições e movimentação, foram 957 anomalias em internações simuladas, todas encontradas e sem alarme falso. **Esse 100% não indica desempenho real**: as simulações seguem regras parecidas com as do detector.

### 5.4 Alertas de ponta a ponta

Cada caso altera um sinal real, acrescenta outra fonte e passa pelo sistema completo:

| Caso | Repetições | Alerta crítico |
|---|---|---|
| Falta de ar na voz e na fala + oxigenação em queda | 105 | 95% |
| Queixa de falta de ar, voz normal + oxigenação em queda | 105 | 95% |
| Queixa de dor no peito + frequência cardíaca alta | 105 | 80% |
| Dose acima do limite + pressão em queda | 105 | 88% |
| Saída do leito à noite + pressão em queda | 20 | 95% |
| **Controles** (uma fonte só, ou consulta sem queixas) | 420 | **0%** |

As perdas vêm da detecção dos sinais, não da fusão. As combinações são regras minhas: o teste mostra que o fluxo funciona, não que as regras estão certas do ponto de vista médico.

## 6. Exemplos de anomalias detectadas

### 6.1 Um alerta completo

Paciente P06, 03/11 às 14:21. A oxigenação já estava baixa, e a consulta termina com queixas e voz ofegante:

| Campo | Conteúdo |
|---|---|
| Prioridade | **Crítica**, risco 13,5 |
| Título | Falta de ar com sinais vitais alterados |
| Evidência dos sinais | 14:03, saturação de oxigênio em 89,8% (limite 90; mediana anterior 93) |
| Evidência da voz | 3,2 palavras entre pausas (normal: 6,2) e 18,5 respirações audíveis por minuto (normal: 3,2) |
| Evidência da fala | "Também senti uma pressão no peito e um pouco de tontura." |
| Conduta sugerida | Avaliar à beira do leito agora; conferir oxigenação e via aérea |
| Destinatários | Médico responsável e enfermagem |

![Painel com o alerta crítico do paciente P06](imagens/painel_alertas.jpg)

Na página de áudio, a equipe vê o trecho que gerou o aviso:

![Transcrição com os termos críticos marcados](imagens/painel_audio.jpg)

### 6.2 Outros exemplos

| Fonte | Paciente | Anomalia |
|---|---|---|
| Sinais vitais (real) | P07 | Saturação de até 74,3%, com mediana anterior de 98 |
| Sinais vitais (real) | P03 | Pressão abaixo de 90 por cerca de 5 horas, com pequenas pausas |
| Prescrição | P04 | Furosemida de 40 para 120 mg por dia (3 vezes) |
| Prescrição | P03 | Heparina iniciada com enoxaparina em uso, dois anticoagulantes |
| Prescrição | P06 | Losartana de 500 mg por dia, acima do limite de 100 |
| Movimentação | P06 | 300 minutos sem se mexer durante o dia |
| Movimentação | P01 | Fora do leito por 20 minutos à noite |
| Vídeo | — | Pendente |

O gráfico abaixo mostra a internação do P03. As faixas são os eventos: vermelho para gravidade alta, laranja para média e cinza para baixa.

![Internação do paciente P03](../artifacts/anomalias/P03.png)

### 6.3 A internação inteira

Na reprodução das 7 internações, 174 eventos viraram **109 alertas, 9 deles críticos**. Outras 54 repetições foram agrupadas para não cansar a equipe.

## 7. Resposta da equipe e tempo real

O comando `uv run monitor` e o painel reproduzem a internação **minuto a minuto**, com relógio acelerado. Um evento só aparece quando já teria sido detectado, com o valor conhecido naquele momento. Há um teste automatizado que garante que nenhum alerta usa informação do futuro.

No painel, a equipe vê os pendentes por prioridade, escreve o que fez e clica em **Atender**. Ficam registrados quem respondeu, quando e em quanto tempo. Vídeo e áudio são analisados sobre a gravação completa e entram na linha do tempo quando ela termina.

## 8. Limitações

1. **Vídeo quase sem medida.** Só a marcha correta foi avaliada com gravação real.
2. **Uma voz só.** Outras pessoas, sotaques e microfones podem exigir novos limites.
3. **Disartria não é detectada.** O enunciado a cita como exemplo no contexto. O sistema cobre cansaço e dificuldade respiratória, que são os exemplos da entrega técnica.
4. **Quem falou não é identificado.** As medidas de voz incluem a fala do médico.
5. **Termos críticos perdem metade das queixas no teste**, principalmente as ditas de forma indireta.
6. **Regras sem validação médica.** Pesos, combinações e condutas são ilustrativos. O limite do nível crítico foi ajustado lendo os próprios alertas, que antes eram 27.
7. **Tempo real simulado e envio simulado.** Nenhuma mensagem sai do computador.
8. **Serviço com data para acabar.** A Microsoft anunciou o fim da análise de sentimento e das frases-chave no Azure Language para 31/03/2029.

## 9. Como reproduzir

```bash
git clone https://github.com/rafaelbarrosleite/fiap-techchallenge-fase4.git
cd fiap-techchallenge-fase4
uv sync
uv run prepare-data
uv run detect-anomalies
uv run evaluate
uv run monitor
uv run streamlit run src/monitoramento/app/ui.py
```

Para analisar novas gravações, use `uv run analyze-video <arquivo>` e `uv run analyze-audio <arquivo>`. O áudio usa a Azure se as chaves estiverem no `.env`; sem elas, há um modo simulado. As gravações originais não estão no repositório, por conterem imagem e voz de pessoas.

## 10. Próximos passos

- Analisar as nove gravações que faltam e ajustar as regras de postura.
- Trocar a lista de termos por um modelo de linguagem em português clínico.
- Gravar outras pessoas, com separação entre médico e paciente.
- Rever pesos, combinações e condutas com profissionais de saúde.

## Referências

- Moody B, Moody G, Villarroel M, Clifford GD, Silva I. *MIMIC-III Waveform Database Matched Subset* (v1.0). PhysioNet, 2020. https://doi.org/10.13026/c2294b. Licença ODbL.
- Cao Z, Hidalgo G, Simon T, Wei SE, Sheikh Y. *OpenPose: Realtime Multi-Person 2D Pose Estimation using Part Affinity Fields*. 2018. https://arxiv.org/abs/1812.08008
- Ultralytics YOLOv8. https://github.com/ultralytics/ultralytics
- Liu FT, Ting KM, Zhou ZH. *Isolation Forest*. IEEE ICDM, 2008.
- Enunciado e rastreabilidade: [`matriz_rastreabilidade.md`](matriz_rastreabilidade.md).
