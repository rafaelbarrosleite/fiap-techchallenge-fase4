# Relatório de anomalias da internação

> Gerado automaticamente. Uso acadêmico: sinais reais do MIMIC-III; prescrições e movimentação sintéticas.

## Resumo

| Paciente | Sinais vitais | Prescrição | Movimentação | Gravidade alta |
|---|---|---|---|---|
| P01 | 14 | 0 | 1 | 6 |
| P02 | 25 | 1 | 2 | 15 |
| P03 | 37 | 1 | 0 | 21 |
| P04 | 15 | 1 | 0 | 7 |
| P05 | 15 | 0 | 0 | 5 |
| P06 | 23 | 1 | 1 | 16 |
| P07 | 15 | 0 | 1 | 9 |

## Avaliação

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

## Eventos por paciente

### P01

![P01](P01.png)

| Início | Fim | Detectado | Evento | Gravidade | Evidência |
|---|---|---|---|---|---|
| 02/11 14:00 | 02/11 14:23 | 02/11 14:02 | Saturação baixa | alta | Saturação de oxigênio chegou a 86,6% (limite 90; mediana anterior 97) |
| 02/11 21:33 | 02/11 21:53 | 02/11 21:35 | Saturação baixa | alta | Saturação de oxigênio chegou a 89% (limite 90; mediana anterior 97) |
| 02/11 22:40 | 02/11 23:03 | 02/11 22:42 | Saturação baixa | alta | Saturação de oxigênio chegou a 86,8% (limite 90; mediana anterior 97) |
| 02/11 23:38 | 03/11 00:46 | 03/11 00:07 | Sem sinal | baixa | Frequência respiratória sem leitura válida por 69 min |
| 03/11 01:32 | 03/11 01:36 | 03/11 01:34 | Saturação baixa | alta | Saturação de oxigênio chegou a 85,1% (limite 90; mediana anterior 97) |
| 03/11 02:05 | 03/11 02:25 | 03/11 02:15 | Saída do leito à noite | alta | Fora do leito por 20 min à noite |
| 03/11 03:04 | 03/11 03:15 | 03/11 03:06 | Saturação baixa | alta | Saturação de oxigênio chegou a 89,1% (limite 90; mediana anterior 98) |
| 03/11 08:33 | 03/11 08:48 | 03/11 08:35 | Combinação incomum de sinais | baixa | Combinação incomum de sinais: pressão sistólica 152,6 mmHg e frequência cardíaca 54,4 bpm |
| 03/11 13:08 | 03/11 13:26 | 03/11 13:10 | Pressão baixa | media | Pressão sistólica chegou a 113,6 mmHg (mediana anterior 157) |
| 03/11 13:43 | 03/11 13:46 | 03/11 13:45 | Combinação incomum de sinais | baixa | Combinação incomum de sinais: pressão sistólica 106 mmHg e frequência cardíaca 46,5 bpm |
| 03/11 13:52 | 03/11 14:57 | 03/11 14:21 | Sem sinal | baixa | Pressão sistólica sem leitura válida por 66 min |
| 03/11 13:55 | 03/11 14:46 | 03/11 14:24 | Sem sinal | baixa | Frequência cardíaca sem leitura válida por 52 min |
| 03/11 13:55 | 03/11 14:47 | 03/11 14:24 | Sem sinal | baixa | Saturação de oxigênio sem leitura válida por 53 min |
| 03/11 13:55 | 03/11 14:46 | 03/11 14:24 | Sem sinal | baixa | Frequência respiratória sem leitura válida por 52 min |
| 03/11 14:49 | 03/11 14:57 | 03/11 14:51 | Frequência cardíaca alta | media | Frequência cardíaca chegou a 115,8 bpm (mediana anterior 58) |

### P02

![P02](P02.png)

| Início | Fim | Detectado | Evento | Gravidade | Evidência |
|---|---|---|---|---|---|
| 02/11 00:54 | 02/11 00:58 | 02/11 00:56 | Respiração rápida | alta | Frequência respiratória chegou a 30,9 irpm (limite 30; mediana anterior 29) |
| 02/11 02:56 | 02/11 04:05 | 02/11 02:58 | Respiração rápida | alta | Frequência respiratória chegou a 35,5 irpm (limite 30; mediana anterior 28) |
| 02/11 04:22 | 02/11 05:06 | 02/11 04:24 | Respiração rápida | alta | Frequência respiratória chegou a 32,3 irpm (limite 30; mediana anterior 29) |
| 02/11 05:51 | 02/11 06:40 | 02/11 05:53 | Respiração rápida | alta | Frequência respiratória chegou a 31,4 irpm (limite 30; mediana anterior 29) |
| 02/11 08:28 | 02/11 09:02 | 02/11 08:30 | Pressão alta | media | Pressão sistólica chegou a 178 mmHg (mediana anterior 130) |
| 02/11 08:53 | 02/11 09:26 | 02/11 08:55 | Respiração rápida | alta | Frequência respiratória chegou a 31,7 irpm (limite 30; mediana anterior 29) |
| 02/11 10:35 | 02/11 11:24 | 02/11 10:37 | Respiração rápida | alta | Frequência respiratória chegou a 37 irpm (limite 30; mediana anterior 28) |
| 02/11 11:35 | 02/11 11:39 | 02/11 11:37 | Pressão alta | alta | Pressão sistólica chegou a 217,5 mmHg (limite 200; mediana anterior 155) |
| 02/11 11:41 | 02/11 11:54 | 02/11 11:43 | Respiração rápida | alta | Frequência respiratória chegou a 32,7 irpm (limite 30; mediana anterior 29) |
| 02/11 12:48 | 02/11 13:18 | 02/11 13:17 | Sem sinal | baixa | Pressão sistólica sem leitura válida por 31 min |
| 02/11 12:49 | 02/11 13:23 | 02/11 12:51 | Respiração rápida | alta | Frequência respiratória chegou a 36,2 irpm (limite 30; mediana anterior 29) |
| 02/11 13:00 | 02/11 13:00 | 02/11 13:00 | Dose acima do limite | alta | losartana: 500 mg/dia, acima do limite de 100 |
| 02/11 13:16 | 02/11 18:06 | 02/11 15:16 | Imobilidade prolongada | media | Sem movimento nem mudança de posição por 290 min durante o dia |
| 02/11 13:54 | 02/11 13:58 | 02/11 13:56 | Respiração rápida | alta | Frequência respiratória chegou a 32,6 irpm (limite 30; mediana anterior 28) |
| 02/11 18:55 | 02/11 18:57 | 02/11 18:57 | Pressão alta | media | Pressão sistólica chegou a 193,7 mmHg (mediana anterior 148) |
| 02/11 19:21 | 02/11 19:25 | 02/11 19:23 | Pressão alta | media | Pressão sistólica chegou a 201,7 mmHg (mediana anterior 149) |
| 02/11 20:06 | 02/11 20:08 | 02/11 20:08 | Pressão alta | media | Pressão sistólica chegou a 193 mmHg (mediana anterior 150) |
| 03/11 00:00 | 03/11 00:02 | 03/11 00:02 | Respiração rápida | alta | Frequência respiratória chegou a 30,6 irpm (limite 30; mediana anterior 22) |
| 03/11 00:32 | 03/11 00:34 | 03/11 00:34 | Respiração rápida | alta | Frequência respiratória chegou a 30,2 irpm (limite 30; mediana anterior 22) |
| 03/11 02:06 | 03/11 03:36 | 03/11 02:36 | Agitação noturna | media | Movimentação intensa no leito por 90 min durante a noite |
| 03/11 07:30 | 03/11 07:47 | 03/11 07:32 | Saturação baixa | media | Saturação de oxigênio chegou a 91,5% (mediana anterior 97) |
| 03/11 11:16 | 03/11 12:22 | 03/11 11:45 | Sem sinal | baixa | Frequência cardíaca sem leitura válida por 67 min |
| 03/11 11:16 | 03/11 12:21 | 03/11 11:45 | Sem sinal | baixa | Frequência respiratória sem leitura válida por 66 min |
| 03/11 11:17 | 03/11 12:21 | 03/11 11:46 | Sem sinal | baixa | Saturação de oxigênio sem leitura válida por 65 min |
| 03/11 11:27 | 03/11 12:23 | 03/11 11:56 | Sem sinal | baixa | Pressão sistólica sem leitura válida por 57 min |
| 03/11 12:55 | 03/11 13:44 | 03/11 12:57 | Respiração rápida | alta | Frequência respiratória chegou a 32,1 irpm (limite 30; mediana anterior 24) |
| 03/11 16:36 | 03/11 17:39 | 03/11 17:05 | Sem sinal | baixa | Pressão sistólica sem leitura válida por 64 min |
| 03/11 16:57 | 03/11 17:23 | 03/11 16:59 | Respiração rápida | alta | Frequência respiratória chegou a 35 irpm (limite 30; mediana anterior 25) |

### P03

![P03](P03.png)

| Início | Fim | Detectado | Evento | Gravidade | Evidência |
|---|---|---|---|---|---|
| 02/11 12:57 | 02/11 15:13 | 02/11 13:26 | Sem sinal | baixa | Pressão sistólica sem leitura válida por 137 min |
| 02/11 13:04 | 02/11 13:15 | 02/11 13:06 | Respiração rápida | alta | Frequência respiratória chegou a 34,2 irpm (limite 30; sem histórico) |
| 02/11 13:40 | 02/11 13:45 | 02/11 13:42 | Frequência cardíaca alta | alta | Frequência cardíaca chegou a 135,4 bpm (limite 130; mediana anterior 127) |
| 02/11 13:40 | 02/11 13:45 | 02/11 13:42 | Saturação baixa | alta | Saturação de oxigênio chegou a 85,5% (limite 90; mediana anterior 93) |
| 02/11 14:27 | 02/11 14:46 | 02/11 14:29 | Frequência cardíaca alta | alta | Frequência cardíaca chegou a 133,5 bpm (limite 130; mediana anterior 128) |
| 02/11 15:23 | 02/11 15:39 | 02/11 15:25 | Pressão baixa | alta | Pressão sistólica chegou a 86,5 mmHg (limite 90; mediana anterior 99) |
| 02/11 16:03 | 02/11 21:03 | 02/11 16:05 | Pressão baixa | alta | Pressão sistólica chegou a 81,7 mmHg (limite 90; mediana anterior 91) |
| 02/11 19:32 | 02/11 19:35 | 02/11 19:34 | Saturação baixa | alta | Saturação de oxigênio chegou a 88% (limite 90; mediana anterior 95) |
| 02/11 21:31 | 02/11 23:06 | 02/11 21:33 | Pressão baixa | alta | Pressão sistólica chegou a 85,8 mmHg (limite 90; mediana anterior 87) |
| 03/11 04:31 | 03/11 04:41 | 03/11 04:33 | Pressão baixa | alta | Pressão sistólica chegou a 89 mmHg (limite 90; mediana anterior 100) |
| 03/11 05:14 | 03/11 05:52 | 03/11 05:16 | Pressão baixa | alta | Pressão sistólica chegou a 78,9 mmHg (limite 90; mediana anterior 99) |
| 03/11 07:08 | 03/11 07:21 | 03/11 07:10 | Saturação baixa | media | Saturação de oxigênio chegou a 92% (mediana anterior 96) |
| 03/11 09:09 | 03/11 10:08 | 03/11 09:11 | Respiração rápida | media | Frequência respiratória chegou a 28,4 irpm (mediana anterior 12) |
| 03/11 12:00 | 03/11 12:00 | 03/11 12:00 | Duplicidade terapêutica | alta | heparina iniciado com enoxaparina em uso (mesma classe: anticoagulante) |
| 03/11 15:00 | 03/11 15:03 | 03/11 15:02 | Respiração lenta | media | Frequência respiratória chegou a 16,9 irpm (mediana anterior 28) |
| 03/11 15:02 | 03/11 15:41 | 03/11 15:04 | Saturação baixa | media | Saturação de oxigênio chegou a 92% (mediana anterior 97) |
| 03/11 15:32 | 03/11 15:49 | 03/11 15:34 | Respiração rápida | alta | Frequência respiratória chegou a 31,8 irpm (limite 30; mediana anterior 28) |
| 03/11 16:13 | 03/11 16:22 | 03/11 16:15 | Respiração lenta | media | Frequência respiratória chegou a 9 irpm (mediana anterior 28) |
| 03/11 16:38 | 03/11 16:42 | 03/11 16:40 | Respiração lenta | media | Frequência respiratória chegou a 20,4 irpm (mediana anterior 28) |
| 03/11 16:42 | 03/11 16:44 | 03/11 16:44 | Pressão baixa | alta | Pressão sistólica chegou a 87,4 mmHg (limite 90; mediana anterior 103) |
| 03/11 16:59 | 03/11 17:09 | 03/11 17:01 | Respiração lenta | alta | Frequência respiratória chegou a 5,5 irpm (limite 8; mediana anterior 28) |
| 03/11 21:34 | 04/11 00:18 | 03/11 21:36 | Pressão baixa | alta | Pressão sistólica chegou a 84 mmHg (limite 90; mediana anterior 103) |
| 04/11 02:55 | 04/11 02:57 | 04/11 02:57 | Respiração rápida | media | Frequência respiratória chegou a 20,3 irpm (mediana anterior 12) |
| 04/11 04:53 | 04/11 06:24 | 04/11 04:55 | Pressão baixa | alta | Pressão sistólica chegou a 80,7 mmHg (limite 90; mediana anterior 96) |
| 04/11 05:04 | 04/11 05:06 | 04/11 05:06 | Saturação baixa | alta | Saturação de oxigênio chegou a 88,2% (limite 90; mediana anterior 97) |
| 04/11 06:44 | 04/11 06:52 | 04/11 06:46 | Saturação baixa | alta | Saturação de oxigênio chegou a 62,2% (limite 90; mediana anterior 97) |
| 04/11 06:54 | 04/11 06:56 | 04/11 06:56 | Frequência cardíaca alta | media | Frequência cardíaca chegou a 124,6 bpm (mediana anterior 108) |
| 04/11 08:27 | 04/11 08:31 | 04/11 08:29 | Respiração rápida | media | Frequência respiratória chegou a 21,5 irpm (mediana anterior 13) |
| 04/11 09:01 | 04/11 09:07 | 04/11 09:03 | Respiração rápida | media | Frequência respiratória chegou a 28,6 irpm (mediana anterior 14) |
| 04/11 11:42 | 04/11 12:11 | 04/11 12:11 | Sem sinal | baixa | Frequência cardíaca sem leitura válida por 30 min |
| 04/11 11:42 | 04/11 12:12 | 04/11 12:11 | Sem sinal | baixa | Pressão sistólica sem leitura válida por 31 min |
| 04/11 11:42 | 04/11 12:12 | 04/11 12:11 | Sem sinal | baixa | Saturação de oxigênio sem leitura válida por 31 min |
| 04/11 11:42 | 04/11 12:11 | 04/11 12:11 | Sem sinal | baixa | Frequência respiratória sem leitura válida por 30 min |
| 04/11 14:34 | 04/11 14:41 | 04/11 14:36 | Combinação incomum de sinais | baixa | Combinação incomum de sinais: frequência respiratória 28,6 irpm e frequência cardíaca 121,9 bpm |
| 04/11 16:33 | 04/11 16:36 | 04/11 16:35 | Combinação incomum de sinais | baixa | Combinação incomum de sinais: frequência cardíaca 122,5 bpm e saturação de oxigênio 97% |
| 04/11 17:18 | 04/11 17:29 | 04/11 17:20 | Frequência cardíaca alta | alta | Frequência cardíaca chegou a 136,9 bpm (limite 130; mediana anterior 113) |
| 04/11 18:13 | 04/11 18:21 | 04/11 18:15 | Pressão baixa | alta | Pressão sistólica chegou a 86,3 mmHg (limite 90; mediana anterior 100) |
| 04/11 18:52 | 04/11 19:52 | 04/11 18:54 | Respiração rápida | alta | Frequência respiratória chegou a 36,5 irpm (limite 30; mediana anterior 23) |

### P04

![P04](P04.png)

| Início | Fim | Detectado | Evento | Gravidade | Evidência |
|---|---|---|---|---|---|
| 02/11 07:15 | 02/11 10:17 | 02/11 07:44 | Sem sinal | baixa | Frequência cardíaca sem leitura válida por 183 min |
| 02/11 07:15 | 02/11 10:25 | 02/11 07:44 | Sem sinal | baixa | Pressão sistólica sem leitura válida por 191 min |
| 02/11 07:15 | 02/11 10:21 | 02/11 07:44 | Sem sinal | baixa | Saturação de oxigênio sem leitura válida por 187 min |
| 02/11 07:15 | 02/11 10:17 | 02/11 07:44 | Sem sinal | baixa | Frequência respiratória sem leitura válida por 183 min |
| 02/11 10:39 | 02/11 10:41 | 02/11 10:41 | Pressão baixa | alta | Pressão sistólica chegou a 89,9 mmHg (limite 90; mediana anterior 96) |
| 02/11 11:45 | 02/11 13:02 | 02/11 12:14 | Sem sinal | baixa | Saturação de oxigênio sem leitura válida por 78 min |
| 02/11 20:51 | 02/11 20:55 | 02/11 20:53 | Saturação baixa | media | Saturação de oxigênio chegou a 93,4% (mediana anterior 98) |
| 02/11 21:24 | 02/11 21:46 | 02/11 21:26 | Saturação baixa | media | Saturação de oxigênio chegou a 92,1% (mediana anterior 98) |
| 03/11 00:08 | 03/11 00:11 | 03/11 00:10 | Pressão baixa | alta | Pressão sistólica chegou a 88,6 mmHg (limite 90; mediana anterior 103) |
| 03/11 00:52 | 03/11 00:59 | 03/11 00:54 | Pressão baixa | alta | Pressão sistólica chegou a 88,5 mmHg (limite 90; mediana anterior 102) |
| 03/11 03:45 | 03/11 03:54 | 03/11 03:47 | Saturação baixa | alta | Saturação de oxigênio chegou a 88,5% (limite 90; mediana anterior 95) |
| 03/11 10:00 | 03/11 10:00 | 03/11 10:00 | Salto de dose | media | furosemida: de 40 para 120 mg/dia (3 vezes) |
| 03/11 13:00 | 03/11 15:01 | 03/11 13:02 | Pressão baixa | alta | Pressão sistólica chegou a 80,5 mmHg (limite 90; mediana anterior 111) |
| 03/11 15:17 | 03/11 15:20 | 03/11 15:19 | Pressão baixa | alta | Pressão sistólica chegou a 89,5 mmHg (limite 90; mediana anterior 90) |
| 03/11 16:12 | 03/11 16:14 | 03/11 16:14 | Pressão baixa | alta | Pressão sistólica chegou a 89,9 mmHg (limite 90; mediana anterior 90) |
| 04/11 06:19 | 04/11 06:21 | 04/11 06:21 | Combinação incomum de sinais | baixa | Combinação incomum de sinais: frequência respiratória 16,4 irpm e saturação de oxigênio 92,3% |

### P05

![P05](P05.png)

| Início | Fim | Detectado | Evento | Gravidade | Evidência |
|---|---|---|---|---|---|
| 02/11 15:32 | 02/11 15:51 | 02/11 15:34 | Pressão alta | media | Pressão sistólica chegou a 143,4 mmHg (mediana anterior 105) |
| 03/11 03:48 | 03/11 03:50 | 03/11 03:50 | Frequência cardíaca alta | media | Frequência cardíaca chegou a 89,3 bpm (mediana anterior 72) |
| 03/11 06:22 | 03/11 06:25 | 03/11 06:24 | Frequência cardíaca alta | media | Frequência cardíaca chegou a 92,3 bpm (mediana anterior 74) |
| 03/11 07:56 | 03/11 08:04 | 03/11 07:58 | Frequência cardíaca alta | media | Frequência cardíaca chegou a 103,6 bpm (mediana anterior 78) |
| 03/11 10:51 | 03/11 11:49 | 03/11 11:20 | Sem sinal | baixa | Frequência cardíaca sem leitura válida por 59 min |
| 03/11 10:51 | 03/11 11:49 | 03/11 11:20 | Sem sinal | baixa | Saturação de oxigênio sem leitura válida por 59 min |
| 03/11 10:51 | 03/11 11:49 | 03/11 11:20 | Sem sinal | baixa | Frequência respiratória sem leitura válida por 59 min |
| 03/11 10:52 | 03/11 11:50 | 03/11 11:21 | Sem sinal | baixa | Pressão sistólica sem leitura válida por 59 min |
| 03/11 19:14 | 03/11 19:41 | 03/11 19:16 | Pressão baixa | alta | Pressão sistólica chegou a 84,7 mmHg (limite 90; mediana anterior 126) |
| 03/11 21:28 | 03/11 21:33 | 03/11 21:30 | Pressão baixa | alta | Pressão sistólica chegou a 87,3 mmHg (limite 90; mediana anterior 118) |
| 03/11 22:44 | 03/11 23:07 | 03/11 22:46 | Pressão baixa | alta | Pressão sistólica chegou a 83,9 mmHg (limite 90; mediana anterior 116) |
| 04/11 01:36 | 04/11 02:12 | 04/11 01:38 | Pressão baixa | alta | Pressão sistólica chegou a 82,6 mmHg (limite 90; mediana anterior 117) |
| 04/11 08:19 | 04/11 08:21 | 04/11 08:21 | Saturação baixa | media | Saturação de oxigênio chegou a 96% (mediana anterior 100) |
| 04/11 08:22 | 04/11 10:03 | 04/11 08:51 | Sem sinal | baixa | Saturação de oxigênio sem leitura válida por 102 min |
| 04/11 09:53 | 04/11 10:00 | 04/11 09:55 | Pressão baixa | alta | Pressão sistólica chegou a 88,9 mmHg (limite 90; mediana anterior 128) |

### P06

![P06](P06.png)

| Início | Fim | Detectado | Evento | Gravidade | Evidência |
|---|---|---|---|---|---|
| 02/11 04:41 | 02/11 04:55 | 02/11 04:43 | Respiração rápida | media | Frequência respiratória chegou a 20,2 irpm (mediana anterior 10) |
| 02/11 07:03 | 02/11 07:05 | 02/11 07:05 | Pressão baixa | alta | Pressão sistólica chegou a 89,3 mmHg (limite 90; mediana anterior 109) |
| 02/11 08:15 | 02/11 08:18 | 02/11 08:17 | Pressão baixa | alta | Pressão sistólica chegou a 89,9 mmHg (limite 90; mediana anterior 107) |
| 02/11 08:52 | 02/11 09:11 | 02/11 08:54 | Respiração rápida | media | Frequência respiratória chegou a 21,4 irpm (mediana anterior 11) |
| 02/11 09:30 | 02/11 09:32 | 02/11 09:32 | Pressão baixa | alta | Pressão sistólica chegou a 87,6 mmHg (limite 90; mediana anterior 104) |
| 02/11 10:03 | 02/11 10:12 | 02/11 10:05 | Frequência cardíaca baixa | media | Frequência cardíaca chegou a 63,1 bpm (mediana anterior 83) |
| 02/11 10:29 | 02/11 10:31 | 02/11 10:31 | Frequência cardíaca baixa | media | Frequência cardíaca chegou a 65,4 bpm (mediana anterior 82) |
| 02/11 10:39 | 02/11 10:44 | 02/11 10:41 | Saturação baixa | media | Saturação de oxigênio chegou a 96% (mediana anterior 100) |
| 02/11 11:29 | 02/11 11:35 | 02/11 11:31 | Pressão baixa | alta | Pressão sistólica chegou a 80,2 mmHg (limite 90; mediana anterior 106) |
| 02/11 12:46 | 02/11 12:51 | 02/11 12:48 | Pressão baixa | alta | Pressão sistólica chegou a 85,3 mmHg (limite 90; mediana anterior 104) |
| 02/11 13:02 | 02/11 18:02 | 02/11 15:02 | Imobilidade prolongada | media | Sem movimento nem mudança de posição por 300 min durante o dia |
| 02/11 16:00 | 02/11 16:00 | 02/11 16:00 | Dose acima do limite | alta | losartana: 500 mg/dia, acima do limite de 100 |
| 02/11 21:16 | 02/11 21:20 | 02/11 21:18 | Pressão baixa | alta | Pressão sistólica chegou a 88,8 mmHg (limite 90; mediana anterior 117) |
| 02/11 21:17 | 02/11 21:49 | 02/11 21:19 | Saturação baixa | alta | Saturação de oxigênio chegou a 84% (limite 90; mediana anterior 95) |
| 03/11 01:36 | 03/11 01:47 | 03/11 01:38 | Pressão baixa | alta | Pressão sistólica chegou a 86,9 mmHg (limite 90; mediana anterior 104) |
| 03/11 04:38 | 03/11 05:10 | 03/11 04:40 | Pressão baixa | alta | Pressão sistólica chegou a 84,9 mmHg (limite 90; mediana anterior 96) |
| 03/11 05:28 | 03/11 05:33 | 03/11 05:30 | Pressão baixa | alta | Pressão sistólica chegou a 88,8 mmHg (limite 90; mediana anterior 96) |
| 03/11 05:45 | 03/11 05:49 | 03/11 05:47 | Saturação baixa | alta | Saturação de oxigênio chegou a 88,7% (limite 90; mediana anterior 96) |
| 03/11 07:30 | 03/11 07:32 | 03/11 07:32 | Pressão baixa | alta | Pressão sistólica chegou a 89,1 mmHg (limite 90; mediana anterior 96) |
| 03/11 13:00 | 03/11 13:04 | 03/11 13:02 | Saturação baixa | alta | Saturação de oxigênio chegou a 86,8% (limite 90; mediana anterior 94) |
| 03/11 13:09 | 03/11 13:46 | 03/11 13:38 | Sem sinal | baixa | Frequência respiratória sem leitura válida por 38 min |
| 03/11 14:03 | 03/11 15:53 | 03/11 14:05 | Saturação baixa | alta | Saturação de oxigênio chegou a 74,9% (limite 90; mediana anterior 93) |
| 03/11 14:17 | 03/11 14:26 | 03/11 14:19 | Frequência cardíaca alta | media | Frequência cardíaca chegou a 120,7 bpm (mediana anterior 100) |
| 03/11 14:58 | 03/11 15:07 | 03/11 15:00 | Frequência cardíaca alta | media | Frequência cardíaca chegou a 122,1 bpm (mediana anterior 101) |
| 03/11 15:54 | 03/11 16:18 | 03/11 15:56 | Pressão baixa | alta | Pressão sistólica chegou a 83,8 mmHg (limite 90; mediana anterior 114) |

### P07

![P07](P07.png)

| Início | Fim | Detectado | Evento | Gravidade | Evidência |
|---|---|---|---|---|---|
| 02/11 13:17 | 02/11 14:38 | 02/11 13:46 | Sem sinal | baixa | Pressão sistólica sem leitura válida por 82 min |
| 02/11 13:25 | 02/11 13:27 | 02/11 13:27 | Saturação baixa | alta | Saturação de oxigênio chegou a 74% (limite 90; sem histórico) |
| 02/11 15:28 | 02/11 15:52 | 02/11 15:30 | Saturação baixa | alta | Saturação de oxigênio chegou a 63,9% (limite 90; mediana anterior 97) |
| 03/11 02:17 | 03/11 02:37 | 03/11 02:27 | Saída do leito à noite | alta | Fora do leito por 20 min à noite |
| 03/11 03:11 | 03/11 03:54 | 03/11 03:40 | Sem sinal | baixa | Saturação de oxigênio sem leitura válida por 44 min |
| 03/11 03:59 | 03/11 04:16 | 03/11 04:01 | Saturação baixa | alta | Saturação de oxigênio chegou a 74,3% (limite 90; mediana anterior 98) |
| 03/11 05:27 | 03/11 05:45 | 03/11 05:29 | Saturação baixa | alta | Saturação de oxigênio chegou a 84,4% (limite 90; mediana anterior 98) |
| 03/11 06:00 | 03/11 06:30 | 03/11 06:02 | Pressão alta | media | Pressão sistólica chegou a 162,5 mmHg (mediana anterior 116) |
| 03/11 06:06 | 03/11 06:21 | 03/11 06:08 | Saturação baixa | alta | Saturação de oxigênio chegou a 76% (limite 90; mediana anterior 97) |
| 03/11 12:36 | 03/11 12:45 | 03/11 12:38 | Saturação baixa | alta | Saturação de oxigênio chegou a 83,3% (limite 90; mediana anterior 99) |
| 03/11 15:16 | 03/11 15:18 | 03/11 15:18 | Saturação baixa | alta | Saturação de oxigênio chegou a 86,9% (limite 90; mediana anterior 99) |
| 03/11 18:47 | 03/11 18:51 | 03/11 18:49 | Respiração rápida | alta | Frequência respiratória chegou a 31,3 irpm (limite 30; mediana anterior 26) |
| 03/11 19:04 | 03/11 19:44 | 03/11 19:33 | Sem sinal | baixa | Saturação de oxigênio sem leitura válida por 41 min |
| 03/11 20:28 | 03/11 20:58 | 03/11 20:57 | Sem sinal | baixa | Saturação de oxigênio sem leitura válida por 31 min |
| 03/11 22:11 | 03/11 22:40 | 03/11 22:40 | Sem sinal | baixa | Saturação de oxigênio sem leitura válida por 30 min |
| 03/11 23:22 | 03/11 23:26 | 03/11 23:24 | Saturação baixa | media | Saturação de oxigênio chegou a 91,5% (mediana anterior 98) |
