---
name: campanha
description: Roda o ciclo de marketing do Radar Imobiliário — mídia e orçamento medem, marketing planeja, criação e vídeo produzem, QA revisa, mídia agenda o orgânico para revisão e tráfego prepara o pago. Use quando o usuário pedir uma campanha, a pauta da semana, stories/posts/reels novos ou um anúncio.
argument-hint: "[tema ou objetivo, ex.: 'lançamento em Sorocaba']"
---

Orquestre a equipe de marketing. Os agentes se comunicam pelos arquivos de `marketing/`
(veja `marketing/README.md`). Tema pedido: $ARGUMENTS

Execute em ordem, um agente por vez, e repasse a cada um o caminho do arquivo produzido pelo anterior:

1. **midia** — gerar o relatório dos últimos 7 dias (orgânico + pago) em `marketing/relatorios/<hoje>.md`.
   Se já existir relatório de hoje, pule esta etapa.
2. **orcamento** — se houve gasto pago desde o último fechamento em `marketing/orcamento/`, fazer o fechamento de hoje.
   Senão, pule.
   **garimpo** — se não houver pesquisa em `marketing/referencias/` dos últimos 7 dias, pesquisar referências sobre o tema.
3. **marketing** — ler o relatório, a pesquisa de referências, o último fechamento e `marketing/marca.md` e escrever o briefing sobre o tema acima em
   `marketing/briefings/<hoje>-<tema>.md`, com status `pronto-para-criacao`.
4. **Pare e mostre ao usuário** um resumo do briefing (peças, textos principais, horários, verba se houver pago) e pergunte
   se aprova ou quer ajustes. Só siga depois da aprovação.
5. **criacao** — produzir as peças estáticas no Canva e registrar os links em `marketing/pecas/<mesmo-nome>.md`.
   **video** — se o briefing tiver reels/vídeo, escrever roteiro e prompts em `marketing/videos/<mesmo-nome>.md`
   (gerar com IA paga só com confirmação do usuário).
6. **qa-anuncios** — revisar peças e vídeos. Se algo for reprovado, devolver a criacao/video com as correções e revisar de novo
   (no máximo 2 voltas; depois, mostre as pendências ao usuário).
7. **Pare e mostre ao usuário** os links das peças, o roteiro dos vídeos e o resultado do QA para aprovação.
8. **midia** — agendar as peças orgânicas aprovadas **para revisão** no Metricool (createScheduledPostForReview) e atualizar o status.
   **trafego** — se o briefing tiver anúncio pago, montar o plano da campanha em `marketing/trafego/campanhas.md` e
   **só subir/ativar depois que o usuário confirmar verba e período**.

No final, mostre: o relatório e o fechamento usados, o briefing, os links das peças e vídeos, o veredito do QA, o que ficou
agendado (data e hora), o plano de tráfego e as pendências (`[DADO A CONFIRMAR]`, itens de `marca.md` não preenchidos).
