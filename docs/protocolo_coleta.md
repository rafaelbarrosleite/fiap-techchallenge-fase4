# Protocolo de coleta de dados

De onde vem cada dado do projeto e como gravar o vídeo e o áudio próprios. O gabarito de cada gravação está em [`configs/gravacoes.yaml`](../configs/gravacoes.yaml).

> **Uso exclusivamente acadêmico.** Vídeos e áudios são encenados por pessoas que consentiram. Nenhum paciente real é gravado.

## 1. Visão geral

| Dado | Origem | Por quê |
|---|---|---|
| Sinais vitais (FC, PA, SpO2, FR) | MIMIC-III Waveform Matched Subset, registros numéricos (PhysioNet, ODbL) | Dados reais de UTI com os três sinais citados no enunciado; acesso aberto |
| Prescrições | Sintético ([`configs/medicamentos.yaml`](../configs/medicamentos.yaml)) | Não há dataset aberto com histórico de prescrição e anomalias rotuladas |
| Movimentação na internação | Sintético | Idem; representa a série que câmeras de quarto produziriam continuamente |
| Vídeo de fisioterapia | Gravação própria | Precisamos de execuções corretas e com erros conhecidos |
| Áudio de consulta | Gravação própria, em português | Idem; a Azure transcreve `pt-BR` |

Tudo é baixado ou gerado por `uv run prepare-data`, que verifica tamanho e SHA-256 dos downloads e registra cada arquivo em `artifacts/data/manifest.json`.

## 2. Sinais vitais

- 16 registros candidatos foram escolhidos lendo só os cabeçalhos: têm FC, PA sistólica, diastólica e média, SpO2 e FR, e duram de 24 h a 72 h.
- Os registros com pelo menos 80% dos minutos com FC, PA sistólica e SpO2 válidos viram os pacientes P01 a P07. Só 7 dos 16 passam do corte (os outros têm de 1% a 77%); preferimos 7 pacientes a afrouxar o critério.
- O MIMIC desloca as datas para o futuro. Mantemos só a hora do dia de início (importa para dia e noite) e usamos uma data fictícia, 02/11/2026.
- Citação: Moody B, Moody G, Villarroel M, Clifford GD, Silva I. *MIMIC-III Waveform Database Matched Subset* (v1.0). PhysioNet, 2020. https://doi.org/10.13026/c2294b

## 3. Dados sintéticos

Gerados com semente fixa sobre a mesma linha do tempo de cada paciente. Uma parte dos pacientes recebe **anomalias injetadas**; o tipo fica na coluna `anomalia`, usada só para avaliar os detectores.

| Série | Anomalias injetadas | Eventos normais que parecem anomalias (para testar falso alarme) |
|---|---|---|
| Prescrições | Salto de dose (3×), dose acima do limite diário (erro de 10×), suspensão abrupta de betabloqueador ou corticoide, duplicidade terapêutica | Ajuste de dose de 1,5×, desmame (metade da dose e depois suspensão), suspensão de antibiótico e antiemético |
| Movimentação | Imobilidade de 5 h durante o dia, agitação noturna de 90 min, saída do leito de madrugada | Reposicionamento a cada 2 a 3 h à noite, fisioterapia fora do leito às 10h30 e 15h30 |

## 4. Vídeo de fisioterapia

### Equipamento e enquadramento

- Celular em pé ou na horizontal, em tripé ou apoiado, **sem mexer** durante o clipe. Os quatro clipes de marcha usam a mesma posição de câmera, porque a área de caminhada é fixa no quadro.
- 720p ou 1080p, 30 fps, MP4.
- **Corpo inteiro no quadro**, da cabeça aos pés, com folga.
- Boa luz, de frente para a pessoa (nunca contra uma janela); fundo liso se possível.
- Roupa justa que contraste com o fundo; nada cobrindo joelhos e cotovelos.
- Clipes de 15 a 40 s, com 2 s parado no início (serve de referência).

### Clipes

| Exercício | Vista | Correto | Erros a encenar |
|---|---|---|---|
| Sentar e levantar da cadeira (5 repetições) | Lateral | Tronco ereto, sentar por completo, subir até ficar em pé | **Amplitude reduzida**: parar no meio, sem sentar. **Inclinação do tronco**: jogar o tronco bem à frente |
| Elevação lateral dos braços (5 repetições) | Frontal | Os dois braços juntos até a altura dos ombros | **Assimetria**: um braço sobe bem menos. **Compensação**: inclinar o tronco para o lado ao subir |
| Marcha no corredor (4 a 5 m, ida e volta) | Frontal | Caminhar no centro, sem objetos no chão | **Obstáculo**: deixar uma mochila ou cadeira no caminho. **Queda simulada**: ajoelhar e deitar devagar, com segurança. **Saída da área**: desviar para fora da faixa marcada |

Nomes dos arquivos e desvios esperados: [`configs/gravacoes.yaml`](../configs/gravacoes.yaml). Grave primeiro um clipe de teste e analise-o antes de gravar o resto:

```bash
uv run analyze-video data/raw/video/marcha_correta.mp4
```

No `relatorio.md`, a postura deve ser medida em pelo menos 70% dos quadros. No `anotado.mp4`, o trapézio amarelo é a área de caminhada: se não coincidir com o corredor, ajuste `exercicios.marcha.zona` em [`configs/video.yaml`](../configs/video.yaml). Na marcha, entre e saia de cena **dentro** dessa área, exceto no clipe de saída da área.

Com o celular em pé, deite-se **atravessado** em relação à câmera e perto do fundo, para o corpo deitado caber no quadro. Só o paciente deve aparecer na cena.

**Segurança:** a "queda" é só encenada, sem impacto. Use colchonete.

## 5. Áudio de consulta

### Equipamento

- Fone com microfone ou o celular a uns 30 cm da boca, em sala silenciosa.
- WAV, PCM 16 bits, mono, 16 kHz (formato recomendado pela Azure). Se o gravador não fizer isso, grave em qualquer formato: o projeto converte com `ffmpeg`.

### Gravações

Dois textos de consulta encenada (médico e paciente), cada um lido de dois jeitos. O mesmo texto com vozes diferentes permite separar o que é dito (Text Analytics) de como é dito (análise acústica).

| Arquivo | Texto | Voz |
|---|---|---|
| `consulta_a_normal.wav` | A: evolução boa, sem sintomas | Normal, ritmo de conversa |
| `consulta_a_cansaco.wav` | A | **Cansado**: mais devagar, voz baixa, pausas longas entre frases |
| `consulta_b_normal.wav` | B: cansaço, falta de ar, dor no peito, tontura | Normal |
| `consulta_b_dispneia.wav` | B | **Falta de ar**: frases quebradas, respiração audível a cada 3 a 5 palavras |

Os textos estão em [`configs/gravacoes.yaml`](../configs/gravacoes.yaml) (`textos`). Leia os dois papéis ou grave com outra pessoa como médico. Cada gravação dura de 40 a 70 s. Mantenha a mesma distância do microfone e o mesmo aparelho nas quatro: o volume da voz é uma das medidas. Leia o texto como está, sem dizer "Médico" e "Paciente".

```bash
uv run analyze-audio data/raw/audio/consulta_*.wav
```

## 6. Limitações

- Encenação não é paciente real: os padrões de voz e de movimento são exagerados em relação à clínica.
- Os indicadores vocais são heurísticos e comparados com a voz normal do mesmo falante; não diagnosticam nada.
- Prescrições e movimentação sintéticas seguem regras simples e conhecidas, o que favorece os detectores. Isso será dito no relatório.
