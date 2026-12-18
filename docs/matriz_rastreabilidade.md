# Matriz de rastreabilidade

Fonte: [`references/IADT - Fase 4 - Tech challenge.pdf`](<references/IADT - Fase 4 - Tech challenge.pdf>). Cada item do enunciado aponta para o código, o teste e a evidência gerada. Os caminhos de código são relativos a `src/monitoramento/`.

✅ feito · 🟡 funciona, mas falta evidência com gravações reais · ⬜ a fazer

## Entregas técnicas

| ID | Item do enunciado | Código | Teste | Evidência | Status |
|---|---|---|---|---|---|
| R1 | Processar vídeos clínicos | `video/capture.py`, `video/analyze.py` | `test_video_analyze.py` | `uv run analyze-video`; 1 de 10 gravações | 🟡 |
| R1.1 | Movimentos fora do padrão, com OpenPose | `video/pose.py`, `video/metrics.py`, `video/deviations.py` | `test_video_pose.py`, `test_video_deviations.py` | Esqueletos simulados; faltam vídeos com erro | 🟡 |
| R1.2 | Objetos e áreas críticas, com YOLOv8 | `video/objects.py`, `configs/video.yaml` (zona) | `test_video_deviations.py` | Área calibrada na marcha correta; faltam obstáculo e saída da área | 🟡 |
| R1.3 | Relatórios automáticos de desvios | `video/report.py` | `test_video_analyze.py` | `relatorio.md` e `relatorio.json` por vídeo | 🟡 |
| R2 | Processar áudios de consultas | `audio/analyze.py` | `test_audio_analyze.py` | [`artifacts/audio/`](../artifacts/audio/), 4 gravações | ✅ |
| R2.1 | Alterações vocais (cansaço, dificuldade respiratória) | `audio/acoustics.py`, `audio/voice_changes.py` | `test_audio_voice.py` | Relatório, seção 5.2 | ✅ |
| R2.2 | Azure Speech to Text | `cloud/azure.py` | `test_cloud_azure.py` | `resposta_azure.json` por gravação; 4,4% de erro | ✅ |
| R2.3 | Termos críticos e sentimentos, com Azure Text Analytics | `cloud/azure.py`, `text/terms.py` | `test_cloud_azure.py`, `test_text_terms.py` | Relatório, seção 5.2 | ✅ |
| R3.1 | Anomalias em sinais vitais (batimentos, pressão, oxigenação) | `anomaly/vitals.py` | `test_anomaly_vitals.py` | [`artifacts/anomalias/relatorio.md`](../artifacts/anomalias/relatorio.md) | ✅ |
| R3.2 | Anomalias na evolução de prescrições | `anomaly/prescriptions.py` | `test_anomaly_rules.py` | Idem; dados sintéticos | ✅ |
| R3.3 | Anomalias na movimentação durante a internação | `anomaly/movement.py` | `test_anomaly_rules.py` | Idem; dados sintéticos | ✅ |
| R3.4 | Alertas automáticos para a equipe médica | `fusion/alerts.py` | `test_fusion.py` | [`artifacts/alertas/relatorio.md`](../artifacts/alertas/relatorio.md); envio simulado | ✅ |

## Objetivos

| ID | Objetivo | Código | Teste | Evidência | Status |
|---|---|---|---|---|---|
| R4 | Análise e fusão de texto, áudio e vídeo | `fusion/sources.py`, `fusion/risk.py` | `test_fusion.py`, `test_evaluation.py` | Relatório, seção 5.4; o vídeo ainda não gerou desvio real | 🟡 |
| R5 | Detecção em tempo real | `stream/replay.py`, `stream/monitor.py`, `app/live.py` | `test_sem_informacao_do_futuro`, `test_app.py` | `uv run monitor` e painel; relógio simulado | ✅ |
| R6 | Serviços em nuvem | `cloud/azure.py` | `test_cloud_azure.py` | Respostas reais em `artifacts/audio/` | ✅ |

## Entregáveis

| ID | Entregável | Onde | Status |
|---|---|---|---|
| E1 | Repositório com o código completo | https://github.com/rafaelbarrosleite/fiap-techchallenge-fase4 | ✅ |
| E2 | Relatório: fluxo multimodal | [`relatorio_tecnico.md`](relatorio_tecnico.md), seção 2 | ✅ |
| E3 | Relatório: modelos por tipo de dado | Seção 4 | ✅ |
| E4 | Relatório: resultados e exemplos de anomalias | Seções 5 e 6; falta o exemplo de vídeo | 🟡 |
| E5 | Vídeo de até 15 minutos no YouTube ou Vimeo | A gravar | ⬜ |

## Citado no contexto e não coberto

| Item | Situação |
|---|---|
| Disartria | Aparece só como exemplo no texto do desafio. A entrega técnica pede cansaço e dificuldades respiratórias, que estão cobertos |
| Vídeos de cirurgia | O enunciado aceita fisioterapia **ou** cirurgia; escolhi fisioterapia |
| AudioSet | Sugestão opcional; traz sons em geral, não consultas |
