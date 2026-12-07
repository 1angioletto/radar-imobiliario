---
name: campanha
description: Roda o ciclo de marketing do Radar Imobiliário — mídia mede, marketing planeja, criação produz no Canva e mídia agenda para revisão no Metricool. Use quando o usuário pedir uma campanha, a pauta da semana ou stories/posts novos.
argument-hint: "[tema ou objetivo, ex.: 'lançamento em Sorocaba']"
---

Orquestre a equipe de marketing. Os agentes se comunicam pelos arquivos de `marketing/`
(veja `marketing/README.md`). Tema pedido: $ARGUMENTS

Execute em ordem, um agente por vez, e repasse a cada um o caminho do arquivo produzido pelo anterior:

1. **midia** — gerar o relatório dos últimos 7 dias (orgânico + pago) em `marketing/relatorios/<hoje>.md`.
   Se já existir relatório de hoje, pule esta etapa.
2. **marketing** — ler esse relatório e `marketing/marca.md` e escrever o briefing sobre o tema acima em
   `marketing/briefings/<hoje>-<tema>.md`, com status `pronto-para-criacao`.
3. **Pare e mostre ao usuário** um resumo do briefing (peças, textos principais, horários) e pergunte se aprova
   ou quer ajustes. Só siga depois da aprovação.
4. **criacao** — produzir as peças no Canva e registrar os links em `marketing/pecas/<mesmo-nome>.md`.
5. **Pare e mostre ao usuário** os links das peças para aprovação.
6. **midia** — agendar as peças aprovadas **para revisão** no Metricool (createScheduledPostForReview) e atualizar o status.

No final, mostre: o relatório usado, o briefing, os links das peças, o que ficou agendado (data e hora) e
as pendências (`[DADO A CONFIRMAR]`, itens de `marca.md` não preenchidos).
