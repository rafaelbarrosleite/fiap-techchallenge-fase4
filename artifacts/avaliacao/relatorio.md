# Avaliação do sistema

> Gerado por `uv run evaluate`. Uso acadêmico, sem valor clínico.

## 1. Áudio e texto

**Erro de transcrição da Azure:** 4,4% das palavras, em 4 gravações. A conta ignora acentos e pontuação, e um número escrito em algarismo conta como erro.

| Gravação | Palavras | Erros | Taxa | Voz: esperado | Voz: obtido | Termos certos | Sentimento negativo |
|---|---|---|---|---|---|---|---|
| consulta_a_normal | 78 | 2 | 2,6% | nada | nada | 0 de 0 | 13% |
| consulta_a_cansaco | 78 | 4 | 5,1% | voz com sinais de cansaço | voz com sinais de cansaço | 0 de 0 | 12% |
| consulta_b_normal | 92 | 4 | 4,3% | nada | nada | 5 de 5 | 79% |
| consulta_b_dispneia | 92 | 5 | 5,4% | fala com sinais de falta de ar | fala com sinais de falta de ar, voz com sinais de cansaço | 5 de 5 | 75% |

![Voz](voz.png)

**Como ler:** são quatro gravações de uma pessoa só, as mesmas usadas para ajustar os limites de voz. Mostra que o método separa esses casos, não o desempenho com outras pessoas.

### Termos críticos em frases novas

As frases foram escritas por nós, em dois conjuntos. Os erros no de ajuste serviram para melhorar o detector; o de teste foi escrito antes dessa melhoria e medido só depois. **A medida que vale é a de teste.** Aqui entra só a lista local de termos, sem a Azure.

| Conjunto | Frases | Termos esperados | Encontrados | Indevidos | Precisão | Recall |
|---|---|---|---|---|---|---|
| ajuste | 60 | 35 | 35 | 0 | 100% | 100% |
| **teste** | 56 | 32 | 16 | 7 | 69,6% | 50% |

| Tipo de frase (teste) | Frases | Certas |
|---|---|---|
| queixa direta | 13 | 11 |
| outro jeito de dizer | 15 | 3 |
| negação ou melhora | 9 | 6 |
| pergunta e resposta | 6 | 4 |
| hipótese, outra pessoa ou neutra | 13 | 9 |

**Como ler:** uma lista de palavras reconhece bem a queixa dita de forma direta e perde a maioria das que são ditas de outro jeito. Por isso ela complementa a escuta da equipe e não a substitui. Um modelo de linguagem treinado em português clínico seria o próximo passo.

| Frase de teste com erro | Não encontrou | Encontrou sem dever |
|---|---|---|
| Meu coração disparou no meio da consulta. | palpitação |  |
| Não é tontura, é falta de ar. | falta de ar |  |
| Me falta o ar quando subo a ladeira. | falta de ar |  |
| Preciso parar para recuperar o fôlego. | falta de ar |  |
| Está difícil puxar o ar. | falta de ar |  |
| Tenho umas pontadas no peito. | dor no peito |  |
| Sinto o peito apertado. | dor no peito |  |
| Fiquei com a vista escura e a cabeça girando. | tontura |  |
| O coração fica pulando dentro do peito. | palpitação |  |
| Não tenho energia nem para sentar. | cansaço |  |
| Fico acabado depois de andar dez metros. | cansaço |  |
| Tem sangue na urina desde cedo. | sangramento |  |
| Ele não reconhece mais a filha. | confusão mental |  |
| Estou ardendo de quente e tremendo de frio. | febre |  |
| O inchaço já melhorou bastante e sumiu. |  | inchaço |
| Deixei de ter falta de ar depois da inalação. |  | falta de ar |
| Palpitação eu nunca senti. |  | palpitação |
| Tem sentido falta de ar? Às vezes, à noite. | falta de ar |  |
| Ficou cansado no exercício? Bastante. | cansaço |  |
| A bula fala em risco de desmaio. |  | desmaio |
| Vamos observar se aparece inchaço. |  | inchaço |
| Uma amiga minha teve dor no peito no mês passado. |  | dor no peito |
| Tenho receio de desmaiar na rua. |  | desmaio |

## 2. Vídeo

**1 de 1** vídeos analisados com o resultado esperado.

| Vídeo | Esperado | Obtido | Certo | Quadros com postura |
|---|---|---|---|---|
| marcha_correta | nada | nada | sim | 88% |

**Avaliação incompleta:** faltam 9 vídeos (sentar_levantar_correto, sentar_levantar_amplitude, sentar_levantar_tronco, elevacao_bracos_correto, elevacao_bracos_assimetria, elevacao_bracos_compensacao, marcha_obstaculo, marcha_queda_simulada, marcha_saida_area). Enquanto não houver vídeos com erro de execução, não há medida de acerto na detecção de desvios.

## 3. Anomalias

![Sinais vitais](sinais.png)


### Sinais vitais

Alterações artificiais de 40 min aplicadas aos sinais reais, em 105 momentos por cenário sem alerta natural por perto. Percentual encontrado por método:

| Alteração | só limites | só desvio do paciente | só Isolation Forest | todos | Atraso mediano |
|---|---|---|---|---|---|
| Frequência cardíaca alta | 29% | 80% | 31% | 81% | 9 min |
| Frequência cardíaca baixa | 28% | 79% | 22% | 93% | 10 min |
| Pressão baixa | 66% | 64% | 9% | 87% | 11 min |
| Saturação baixa | 78% | 77% | 38% | 97% | 10 min |
| Respiração rápida | 73% | 65% | 27% | 88% | 10 min |
| Piora discreta de vários sinais | 61% | 27% | 52% | 74% | 12 min |
| Alertas por paciente-dia nos dados reais | 5,9 | 4,2 | 2,1 | 9,0 | |

Os sinais reais não têm gabarito: os alertas por dia são volume de trabalho para a equipe, não alarmes falsos.

### Prescrições e movimentação

Novas internações geradas com outras sementes:

| Fonte | Internações | Anomalias | Encontradas | Alarmes falsos |
|---|---|---|---|---|
| Prescrições | 700 | 400 | 400 | 0 |
| Movimentação | 700 | 557 | 557 | 0 |

**Como ler:** os dados sintéticos seguem regras simples, parecidas com as dos detectores. O acerto mostra que as regras estão bem implementadas, não o desempenho com prescrições e pacientes reais.

## 4. Alertas de ponta a ponta

Cada caso foi repetido em momentos calmos dos pacientes: o sinal real é alterado, a análise da consulta entra 15 minutos depois, e tudo passa pelos detectores, pela fusão e pelo motor de alertas. Os controles não podem gerar alerta crítico.

| Caso | Alerta esperado | Repetições | Certo | Geraram crítico | Minutos até o alerta |
|---|---|---|---|---|---|
| Falta de ar na voz e na fala + saturação em queda | crítico | 105 | 95,2% | 100 | 16 |
| Queixa de falta de ar com voz normal + saturação em queda | crítico | 105 | 95,2% | 100 | 16 |
| Queixa de dor no peito + frequência cardíaca alta | crítico | 105 | 80% | 84 | 16 |
| Dose acima do limite + pressão em queda | crítico | 105 | 87,6% | 92 | 10 |
| Saída do leito à noite + pressão em queda | crítico | 20 | 95% | 19 | 20 |
| Controle: saturação em queda, consulta sem queixas | alto | 105 | 77,1% | 0 | 11 |
| Controle: consulta com queixas, sinais estáveis | alto | 105 | 100% | 0 | — |
| Controle: dose acima do limite, sinais estáveis | alto | 105 | 100% | 0 | — |
| Controle: consulta sem queixas, sinais estáveis | nenhum | 105 | 100% | 0 | — |

Na saturação em queda com consulta sem queixas, o alerta "alto" exige passar do limite de 90%; nos demais casos dela a queda ficou acima disso e gerou um alerta médio ou nenhum.

**Como ler:** os minutos contam desde o início da alteração no sinal. As combinações são regras nossas, então o teste mede se o fluxo inteiro funciona e quanto se perde na detecção dos sinais, não a validade clínica das regras.
