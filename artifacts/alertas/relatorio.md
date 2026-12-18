# Relatório de alertas

> Gerado automaticamente por `uv run monitor`. Uso acadêmico: os sinais são do MIMIC-III; a consulta e a fisioterapia são encenadas por outra pessoa e ligadas aos pacientes em `configs/fusao.yaml`.

- **Eventos recebidos:** 174
- **Alertas emitidos:** 109 (8,8 por paciente-dia)
- **Por prioridade:** crítico 9; alto 53; médio 32; técnico 15
- **Repetições agrupadas, sem alerta novo:** 54
- **Críticos repassados ao plantão:** 9 (nesta simulação ninguém responde aos alertas)
- **Gravações do cenário ainda não analisadas:** marcha_saida_area, marcha_obstaculo, sentar_levantar_tronco, sentar_levantar_correto, marcha_queda_simulada, elevacao_bracos_assimetria, elevacao_bracos_correto, elevacao_bracos_compensacao, sentar_levantar_amplitude

## Alertas críticos

### A0037 · P06 · 02/11 21:18 · Pressão ou batimentos baixos depois de dose fora do esperado

Risco 7,5 (crítico). Para: Médico responsável, Enfermagem.

- 02/11 16:00 [prescricao] Dose acima do limite: losartana: 500 mg/dia, acima do limite de 100
- 02/11 21:16 [sinais_vitais] Pressão baixa: Pressão sistólica em 88,8 mmHg (limite 90; mediana anterior 117)

**Conduta sugerida:** Rever a prescrição antes da próxima dose e medir a pressão de novo.

### A0045 · P06 · 03/11 01:38 · Pressão ou batimentos baixos depois de dose fora do esperado

Risco 7,5 (crítico). Para: Médico responsável, Enfermagem.

- 02/11 16:00 [prescricao] Dose acima do limite: losartana: 500 mg/dia, acima do limite de 100
- 03/11 01:36 [sinais_vitais] Pressão baixa: Pressão sistólica em 88,3 mmHg (limite 90; mediana anterior 104)

**Conduta sugerida:** Rever a prescrição antes da próxima dose e medir a pressão de novo.

### A0046 · P01 · 03/11 02:15 · Risco crítico em mais de uma fonte

Risco 6 (crítico). Para: Médico responsável, Enfermagem.

- 03/11 01:32 [sinais_vitais] Saturação baixa: Saturação de oxigênio chegou a 85,1% (limite 90; mediana anterior 97)
- 03/11 02:05 [movimentacao] Saída do leito à noite: Fora do leito por 10 min à noite

**Conduta sugerida:** Reavaliar o paciente; mais de uma fonte indica piora.

### A0053 · P07 · 03/11 04:02 · Risco crítico em mais de uma fonte

Risco 6 (crítico). Para: Médico responsável, Enfermagem.

- 03/11 02:17 [movimentacao] Saída do leito à noite: Fora do leito por 20 min à noite
- 03/11 03:59 [sinais_vitais] Saturação baixa: Saturação de oxigênio em 74,4% (mediana anterior 98)

**Conduta sugerida:** Reavaliar o paciente; mais de uma fonte indica piora.

### A0062 · P06 · 03/11 07:32 · Pressão ou batimentos baixos depois de dose fora do esperado

Risco 7,5 (crítico). Para: Médico responsável, Enfermagem.

- 02/11 16:00 [prescricao] Dose acima do limite: losartana: 500 mg/dia, acima do limite de 100
- 03/11 07:30 [sinais_vitais] Pressão baixa: Pressão sistólica chegou a 89,1 mmHg (limite 90; mediana anterior 96)

**Conduta sugerida:** Rever a prescrição antes da próxima dose e medir a pressão de novo.

### A0072 · P04 · 03/11 13:02 · Pressão ou batimentos baixos depois de dose fora do esperado

Risco 7 (crítico). Para: Médico responsável, Enfermagem.

- 03/11 10:00 [prescricao] Salto de dose: furosemida: de 40 para 120 mg/dia (3 vezes)
- 03/11 13:00 [sinais_vitais] Pressão baixa: Pressão sistólica em 86,8 mmHg (limite 90; mediana anterior 111)

**Conduta sugerida:** Rever a prescrição antes da próxima dose e medir a pressão de novo.

### A0078 · P06 · 03/11 14:21 · Falta de ar com sinais vitais alterados

Risco 13,5 (crítico). Para: Médico responsável, Enfermagem.

- 03/11 14:03 [sinais_vitais] Saturação baixa: Saturação de oxigênio em 89,8% (limite 90; mediana anterior 93)
- 03/11 14:20 [audio] Fala com sinais de falta de ar: palavras entre pausas 3,2 (normal: 6,2); respirações audíveis por minuto 18,5 (normal: 3,2)
- 03/11 14:20 [audio] Dor no peito: “pressão no peito” em: Também senti uma pressão no peito e um pouco de tontura.
- 03/11 14:20 [audio] Falta de ar: “falta de ar” em: Sentiu falta de ar? Sim, senti.
- 03/11 14:20 [audio] Cansaço: “cansaço” em: Estou com muito cansaço.
- 03/11 14:20 [audio] Voz com sinais de cansaço: ritmo da fala 98,8 palavras/min (normal: 150,5); fração do tempo em pausa 0,42 (normal: 0,25); variação do tom 5,7 semitons (normal: 7,5)
- 03/11 14:20 [audio] Inchaço: “inchadas” em: À noite, minhas pernas estão inchadas.
- 03/11 14:20 [audio] Tontura: “tontura” em: Também senti uma pressão no peito e um pouco de tontura.

**Conduta sugerida:** Avaliar à beira do leito agora; conferir oxigenação e via aérea.

### A0082 · P03 · 03/11 15:11 · Falta de ar com sinais vitais alterados

Risco 12,5 (crítico). Para: Médico responsável, Enfermagem.

- 03/11 15:02 [sinais_vitais] Saturação baixa: Saturação de oxigênio em 92% (mediana anterior 97)
- 03/11 15:10 [audio] Falta de ar: “falta de ar” em: Sentiu falta de ar? Senti sim.
- 03/11 15:10 [audio] Dor no peito: “pressão no peito” em: Também sentiu uma pressão no peito e um pouco de tontura.
- 03/11 15:10 [audio] Cansaço: “cansaço” em: Estou com muito cansaço.
- 03/11 15:10 [audio] Inchaço: “inchadas” em: Agora está mais fraca, mas voltou 2 vezes depois de ontem à noite e as pernas estão inchadas.
- 03/11 15:10 [audio] Tontura: “tontura” em: Também sentiu uma pressão no peito e um pouco de tontura.

**Conduta sugerida:** Avaliar à beira do leito agora; conferir oxigenação e via aérea.

### A0086 · P06 · 03/11 15:56 · Pressão ou batimentos baixos depois de dose fora do esperado

Risco 16,5 (crítico). Para: Médico responsável, Enfermagem.

- 02/11 16:00 [prescricao] Dose acima do limite: losartana: 500 mg/dia, acima do limite de 100
- 03/11 15:54 [sinais_vitais] Pressão baixa: Pressão sistólica em 83,8 mmHg (limite 90; mediana anterior 114)

**Conduta sugerida:** Rever a prescrição antes da próxima dose e medir a pressão de novo.

## Todos os alertas

| Momento | Alerta | Paciente | Prioridade | Motivo | Risco |
|---|---|---|---|---|---|
| 02/11 00:56 | A0001 | P02 | alto | Respiração rápida | 3 |
| 02/11 02:58 | A0002 | P02 | alto | Respiração rápida | 3 |
| 02/11 04:43 | A0003 | P06 | médio | Respiração rápida | 2 |
| 02/11 05:53 | A0004 | P02 | alto | Respiração rápida | 3 |
| 02/11 07:05 | A0005 | P06 | alto | Pressão baixa | 3 |
| 02/11 07:44 | A0006 | P04 | técnico | Sem sinal | 0 |
| 02/11 08:30 | A0007 | P02 | médio | Pressão alta | 2 |
| 02/11 08:54 | A0008 | P06 | médio | Respiração rápida | 3 |
| 02/11 08:55 | A0009 | P02 | alto | Respiração rápida | 3 |
| 02/11 09:32 | A0010 | P06 | alto | Pressão baixa | 3 |
| 02/11 10:05 | A0011 | P06 | médio | Frequência cardíaca baixa | 3 |
| 02/11 10:41 | A0012 | P04 | alto | Pressão baixa | 3 |
| 02/11 10:41 | A0013 | P06 | médio | Saturação baixa | 2 |
| 02/11 11:37 | A0014 | P02 | alto | Pressão alta | 3 |
| 02/11 11:43 | A0015 | P02 | alto | Respiração rápida | 3 |
| 02/11 12:14 | A0016 | P04 | técnico | Sem sinal | 0 |
| 02/11 12:48 | A0017 | P06 | alto | Pressão baixa | 3 |
| 02/11 13:00 | A0018 | P02 | alto | Dose acima do limite | 4,5 |
| 02/11 13:06 | A0019 | P03 | alto | Respiração rápida | 3 |
| 02/11 13:17 | A0020 | P02 | técnico | Sem sinal | 4,5 |
| 02/11 13:26 | A0021 | P03 | técnico | Sem sinal | 3 |
| 02/11 13:27 | A0022 | P07 | alto | Saturação baixa | 3 |
| 02/11 13:42 | A0023 | P03 | alto | Frequência cardíaca alta | 3 |
| 02/11 13:46 | A0024 | P07 | técnico | Sem sinal | 3 |
| 02/11 13:56 | A0025 | P02 | alto | Respiração rápida | 4,5 |
| 02/11 14:02 | A0026 | P01 | médio | Saturação baixa | 2 |
| 02/11 14:10 | A0027 | P01 | alto | Saturação baixa | 3 |
| 02/11 15:02 | A0028 | P06 | médio | Imobilidade prolongada | 2 |
| 02/11 15:16 | A0029 | P02 | médio | Imobilidade prolongada | 3,5 |
| 02/11 15:25 | A0030 | P03 | alto | Pressão baixa | 3 |
| 02/11 15:30 | A0031 | P07 | alto | Saturação baixa | 3 |
| 02/11 15:34 | A0032 | P05 | médio | Pressão alta | 2 |
| 02/11 16:00 | A0033 | P06 | alto | Dose acima do limite | 3,5 |
| 02/11 18:57 | A0034 | P02 | médio | Pressão alta | 5,5 |
| 02/11 19:34 | A0035 | P03 | alto | Saturação baixa | 3 |
| 02/11 20:53 | A0036 | P04 | médio | Saturação baixa | 2 |
| 02/11 21:18 | A0037 | P06 | crítico | Pressão ou batimentos baixos depois de dose fora do esperado | 7,5 |
| 02/11 21:19 | A0038 | P06 | alto | Saturação baixa | 7,5 |
| 02/11 21:33 | A0039 | P03 | alto | Pressão baixa | 3 |
| 02/11 21:35 | A0040 | P01 | alto | Saturação baixa | 3 |
| 03/11 00:02 | A0041 | P02 | alto | Respiração rápida | 4,5 |
| 03/11 00:07 | A0042 | P01 | técnico | Sem sinal | 0 |
| 03/11 00:10 | A0043 | P04 | alto | Pressão baixa | 3 |
| 03/11 01:34 | A0044 | P01 | alto | Saturação baixa | 3 |
| 03/11 01:38 | A0045 | P06 | crítico | Pressão ou batimentos baixos depois de dose fora do esperado | 7,5 |
| 03/11 02:15 | A0046 | P01 | crítico | Risco crítico em mais de uma fonte | 6 |
| 03/11 02:27 | A0047 | P07 | alto | Saída do leito à noite | 3 |
| 03/11 02:36 | A0048 | P02 | médio | Agitação noturna | 3,5 |
| 03/11 03:40 | A0049 | P07 | técnico | Sem sinal | 3 |
| 03/11 03:47 | A0050 | P04 | alto | Saturação baixa | 3 |
| 03/11 03:50 | A0051 | P05 | médio | Frequência cardíaca alta | 2 |
| 03/11 04:01 | A0052 | P07 | médio | Saturação baixa | 5 |
| 03/11 04:02 | A0053 | P07 | crítico | Risco crítico em mais de uma fonte | 6 |
| 03/11 04:33 | A0054 | P03 | alto | Pressão baixa | 3 |
| 03/11 04:40 | A0055 | P06 | alto | Pressão baixa | 7,5 |
| 03/11 05:47 | A0056 | P06 | alto | Saturação baixa | 7,5 |
| 03/11 06:02 | A0057 | P07 | médio | Pressão alta | 3 |
| 03/11 06:08 | A0058 | P07 | alto | Saturação baixa | 3 |
| 03/11 06:24 | A0059 | P05 | médio | Frequência cardíaca alta | 2 |
| 03/11 07:10 | A0060 | P03 | médio | Saturação baixa | 2 |
| 03/11 07:32 | A0061 | P02 | médio | Saturação baixa | 3,5 |
| 03/11 07:32 | A0062 | P06 | crítico | Pressão ou batimentos baixos depois de dose fora do esperado | 7,5 |
| 03/11 09:11 | A0063 | P03 | médio | Respiração rápida | 2 |
| 03/11 10:00 | A0064 | P04 | médio | Salto de dose | 1 |
| 03/11 11:01 | A0065 | P07 | médio | Voz com sinais de cansaço | 2 |
| 03/11 11:20 | A0066 | P05 | técnico | Sem sinal | 0 |
| 03/11 11:45 | A0067 | P02 | técnico | Sem sinal | 1,5 |
| 03/11 12:00 | A0068 | P03 | alto | Duplicidade terapêutica | 1,5 |
| 03/11 12:38 | A0069 | P07 | médio | Saturação baixa | 4 |
| 03/11 12:42 | A0070 | P07 | alto | Saturação baixa | 5 |
| 03/11 12:57 | A0071 | P02 | alto | Respiração rápida | 4,5 |
| 03/11 13:02 | A0072 | P04 | crítico | Pressão ou batimentos baixos depois de dose fora do esperado | 7 |
| 03/11 13:02 | A0073 | P06 | alto | Saturação baixa | 4,5 |
| 03/11 13:10 | A0074 | P01 | médio | Pressão baixa | 2 |
| 03/11 13:38 | A0075 | P06 | técnico | Sem sinal | 4,5 |
| 03/11 14:19 | A0076 | P06 | médio | Frequência cardíaca alta | 4,5 |
| 03/11 14:21 | A0077 | P01 | técnico | Sem sinal | 2 |
| 03/11 14:21 | A0078 | P06 | crítico | Falta de ar com sinais vitais alterados | 13,5 |
| 03/11 14:51 | A0079 | P01 | médio | Frequência cardíaca alta | 2 |
| 03/11 15:02 | A0080 | P03 | médio | Respiração lenta | 3,5 |
| 03/11 15:04 | A0081 | P03 | médio | Saturação baixa | 3,5 |
| 03/11 15:11 | A0082 | P03 | crítico | Falta de ar com sinais vitais alterados | 12,5 |
| 03/11 15:18 | A0083 | P07 | alto | Saturação baixa | 5 |
| 03/11 15:19 | A0084 | P04 | alto | Pressão baixa | 7 |
| 03/11 15:34 | A0085 | P03 | alto | Respiração rápida | 13,5 |
| 03/11 15:56 | A0086 | P06 | crítico | Pressão ou batimentos baixos depois de dose fora do esperado | 16,5 |
| 03/11 16:44 | A0087 | P03 | alto | Pressão baixa | 13,5 |
| 03/11 16:59 | A0088 | P02 | alto | Respiração rápida | 3 |
| 03/11 17:03 | A0089 | P03 | alto | Respiração lenta | 13,5 |
| 03/11 17:05 | A0090 | P02 | técnico | Sem sinal | 3 |
| 03/11 18:49 | A0091 | P07 | alto | Respiração rápida | 3 |
| 03/11 19:16 | A0092 | P05 | alto | Pressão baixa | 3 |
| 03/11 19:33 | A0093 | P07 | técnico | Sem sinal | 3 |
| 03/11 21:30 | A0094 | P05 | alto | Pressão baixa | 3 |
| 03/11 21:36 | A0095 | P03 | alto | Pressão baixa | 4,5 |
| 03/11 23:24 | A0096 | P07 | médio | Saturação baixa | 2 |
| 04/11 01:38 | A0097 | P05 | alto | Pressão baixa | 3 |
| 04/11 02:57 | A0098 | P03 | médio | Respiração rápida | 3,5 |
| 04/11 04:55 | A0099 | P03 | alto | Pressão baixa | 4,5 |
| 04/11 05:06 | A0100 | P03 | alto | Saturação baixa | 4,5 |
| 04/11 06:56 | A0101 | P03 | médio | Frequência cardíaca alta | 4,5 |
| 04/11 08:21 | A0102 | P05 | médio | Saturação baixa | 2 |
| 04/11 08:29 | A0103 | P03 | médio | Respiração rápida | 3,5 |
| 04/11 08:51 | A0104 | P05 | técnico | Sem sinal | 2 |
| 04/11 09:55 | A0105 | P05 | alto | Pressão baixa | 3 |
| 04/11 12:11 | A0106 | P03 | técnico | Sem sinal | 0 |
| 04/11 17:20 | A0107 | P03 | alto | Frequência cardíaca alta | 3 |
| 04/11 18:15 | A0108 | P03 | alto | Pressão baixa | 3 |
| 04/11 18:54 | A0109 | P03 | alto | Respiração rápida | 3 |
