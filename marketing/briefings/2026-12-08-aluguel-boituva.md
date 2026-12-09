---
status: pronto-para-qa
tema: Aluguel em Boituva — novo reel para o anúncio pago (Facebook) e sequência de stories orgânicos (Instagram)
objetivo: cadastros de clientes no teste grátis (perfil pessoa) vindos de /alugar/boituva; o clique já funciona, agora o foco é o clique virar cadastro
publico: público final que procura casa ou apê para alugar em Boituva (módulo Aluguel)
periodo: stories em 15/12 e 18/12/2026; reel pago em nova campanha de 13/12 a 19/12/2026 (condicionada, ver peça 1)
baseado_no_relatorio: relatorios/2026-12-08.md
referencias: referencias/2026-12-08-aluguel.md
orcamento: orcamento/2026-12-08.md
video: pronto-para-qa
---

# Briefing: aluguel em Boituva (reel pago + stories orgânicos)

## Por que agora

**O que os números mostram (relatório e fechamento de 08/12, campanha "Aluguel Boituva - Reel bairro - dez/26", só Facebook):**
- R$ 12,79 gastos, 1.311 impressões, 55 cliques no link. **CTR de 4,2% e CPC de ~R$ 0,23.** O anúncio atrai clique.
- ~61 visitantes reais e **0 cadastros de clientes**. Os 2 cadastros do período são contas de admin. O funil quebra entre clique e cadastro.
- 53 dos ~61 visitantes caíram em `/entrar` (destino antigo). Só 8 viram `/alugar/boituva`. **A página nova quase não foi testada.**
- A entrega caiu depois da edição de 08/12 (R$ 1,51 entre 10h e 13h), provável nova fase de aprendizado.
- Orçamento: **manter R$ 20/dia até 12/12, sem escalar.** Gatilho: ao chegar a ~R$ 30 gastos com 0 cadastros vindos de `/alugar/boituva`, cortar e revisar página/oferta. Saldo estimado ~R$ 117 (não lido na conta).
- Orgânico: alcance de 3 contas, 49 visualizações e 2 seguidores. A base é pequena demais para julgar formato. O story em 4:5 saiu cortado: **story sempre em 9:16**.
- Melhores horários no Instagram (índice Metricool): sexta 10h (6734), quarta 10h (6506), quinta 10h (6275), terça 10h (4942). 12h vem logo atrás (quinta 12h 5730, sexta 12h 5909). Sábado e domingo valem cerca de metade.

**O que muda neste briefing:** o novo reel fala exatamente o que a página `/alugar/boituva` mostra (mesmo número, mesma chamada "ver grátis"), para que quem clica encontre na página a promessa do anúncio. O CTA de todas as peças leva para `/alugar/boituva`, com utm_* próprias por peça.

**Dados reais do Radar usados (consultados em 08/12/2026 à tarde: API pública `/api/publico/vitrine/boituva?modulo=aluguel` e BigQuery `vw_oportunidades_web`, só leitura):**
- Boituva, aluguel: **121 anúncios em 29 bairros**. **15 classificados como "oportunidade forte"** (bem abaixo do preço normal do bairro). É exatamente a frase do topo da página: "Hoje o Radar encontrou 15 aluguéis bem abaixo do preço normal do bairro, entre 121 anúncios em 29 bairros de Boituva."
- Exemplo que aparece na amostra da página: **apartamento de 2 quartos no Centro, 108 m², R$ 2.200/mês. No preço normal do bairro seria ~R$ 3.190** (31% abaixo).
- Outros exemplos com tamanho plausível (80 a 140 m²), da lista de oportunidades fortes: apê de 2 quartos no Recanto das Primaveras II por R$ 2.220; apê de 2 quartos no Águia da Castelo por R$ 1.900; casa de 3 quartos no Residencial Faculdade por R$ 1.900.
- **Não usar:** as casas com área de 400 m² ou mais (Portal das Estrelas I, Portal dos Pássaros I, Green Ville II, Jardim Santa Adélia, casa do Centro de R$ 10.000). A área ali provavelmente é do terreno e infla o "abaixo do bairro". Também não usar descontos de 60% ou mais.
- **Os números mudam todo dia.** Antes de publicar ou subir qualquer peça, conferir em `/alugar/boituva` se ainda valem "121 / 29 / 15" e o card do Centro. Se mudaram, trocar pelo número do dia. Se o card do Centro saiu da amostra, usar `[DADO A CONFIRMAR]` e pedir ao usuário outro exemplo da página.

## Regras para a criação (valem para todas as peças)
- **Visual (`marca.md`):** fundo verde escuro `#093007`, texto branco, números e CTA em laranja `#F78524` (no máximo 2 elementos laranja por quadro). Títulos em Montserrat ExtraBold, caixa alta. Logo pequeno no canto ou rodapé.
- **Formatos:** reel e stories em 9:16 (1080x1920), com 250 px livres em cima e embaixo. Versão de feed do reel em 4:5 (1080x1350), com o texto reposicionado, não cortado.
- **Rodapé de fonte em toda peça com número:** "Fonte: Radar Imobiliário, anúncios de aluguel ativos em Boituva em 08/12/2026" (trocar a data se o número for atualizado).
- **Linguagem do público final:** "preço normal do bairro", "abaixo do normal", "bairro com muita procura". Nada de "mediana", "liquidez", "m²" no texto grande.
- **Proibido:** "garantido", "sem risco", "ficar rico", "sem fiador"/"sem caução" (o Radar não é imobiliária), urgência falsa ("só hoje"), nome de portal ou concorrente.
- **Não prometer alerta.** Ainda não existe no site o botão "receber alerta". Nenhuma peça fala "receba o alerta" ou "a gente te avisa".
- **Imagens:** nada de fotos de imóveis dos portais (são de terceiros). Use card gráfico da marca com bairro, quartos e preço. Na gravação de tela de `/alugar/boituva`, **desfocar as fotos dos cards** e mostrar só o selo laranja "X% abaixo do bairro", o preço e o "preço normal do bairro".
- **Categoria Moradia da Meta:** sem segmentação por idade, gênero ou CEP (isso é do `trafego`, só registrar). Se usar voz ou pessoa gerada por IA, `rotulo_ia: sim`.

## Links (UTM própria por peça)
Base: `https://radar-imobiliario-726278936008.us-central1.run.app/alugar/boituva`
A página guarda as UTMs no navegador e as envia no cadastro (o botão "Ver todos grátis" leva para `/entrar?perfil=pessoa`).

| Peça | Link completo |
|---|---|
| Reel pago, gancho A, 9:16 | `.../alugar/boituva?utm_source=facebook&utm_medium=paid_social&utm_campaign=aluguel-boituva-1312&utm_content=reel-a-916` |
| Reel pago, gancho A, 4:5 | `...&utm_content=reel-a-45` (mesmos source/medium/campaign) |
| Reel pago, gancho B | `...&utm_content=reel-b-916` / `reel-b-45` |
| Reel pago, gancho C | `...&utm_content=reel-c-916` / `reel-c-45` |
| Stories 15/12 | `.../alugar/boituva?utm_source=instagram&utm_medium=story&utm_campaign=aluguel-boituva-1512&utm_content=q5-link` |
| Stories 18/12 | `.../alugar/boituva?utm_source=instagram&utm_medium=story&utm_campaign=aluguel-boituva-1812&utm_content=q5-link` |

Alternativa (só se a página `/alugar/boituva` estiver fora do ar): `https://radar-imobiliario-726278936008.us-central1.run.app/entrar?perfil=pessoa` com as mesmas UTMs.

---

## Peças

### 1. Reel / anúncio pago: "Aluguel em Boituva: compare antes de fechar" (roteiro para o agente `video`)
- **Formato:** reels/vídeo, 9:16 (Reels e Stories do Facebook) e 4:5 (feed do Facebook, e Instagram se for liberado). Duração alvo 20 s (mínimo 15 s, máximo 30 s). Legenda grande queimada no vídeo (a maioria assiste sem som).
- **Objetivo:** clique qualificado que vire cadastro. O texto do vídeo repete a frase do topo da página para a pessoa reconhecer o que viu no anúncio.
- **Público:** quem procura casa ou apê para alugar em Boituva (campanha: Boituva +17 km, categoria Moradia).
- **Destino:** `/alugar/boituva` com a UTM do gancho (tabela acima).
- **Padrões de referência usados (garimpo 08/12):**
  - Gancho A: **pergunta com a objeção da pessoa** (ref. 3, Bortolini, e gancho pronto 9: "Antes de assinar o contrato...").
  - Gancho B: **card "bairro | preço"**, o preço visível escolhe quem clica (ref. 8, catálogo bairro + preço, e ref. 1, filtro de preço).
  - Gancho C: **número real no lugar da urgência vaga** (ref. 9, "os melhores não esperam", provado com dado) e **cobertura local** (ref. 7).
  - Miolo: **lista de 3 itens do que a pessoa vê** (ref. 6, lista com marcação). CTA: **contato leve, "ver grátis" em vez de "agende visita"** (padrão 4 do resumo; evita o CTA de alta fricção das refs. 1 e 6).

**Os 3 ganchos para teste A/B (0 a 3 s; o resto do vídeo é igual):**
| Gancho | Texto na tela (caixa alta) | Narração/fala |
|---|---|---|
| A (pergunta) | "VAI ALUGAR EM BOITUVA? ANTES DE ASSINAR, VEJA SE O PREÇO É JUSTO." | "Vai alugar em Boituva? Antes de assinar, veja se o preço é justo." |
| B (card de preço) | Card: "APÊ 2 QUARTOS · CENTRO" / "R$ 2.200/MÊS" (laranja) / "Preço normal do bairro: ~R$ 3.190" | "Apê de dois quartos no Centro de Boituva por 2.200. O normal do bairro é uns 3.190." |
| C (número) | "15 ALUGUÉIS EM BOITUVA ESTÃO BEM ABAIXO DO PREÇO NORMAL DO BAIRRO HOJE" (15 em laranja) | "Hoje, 15 aluguéis em Boituva estão bem abaixo do preço normal do bairro." |

**Roteiro quadro a quadro (versão de 20 s):**
| Tempo | Imagem | Narração | Texto na tela |
|---|---|---|---|
| 0–3 s | Gancho A, B ou C (acima). A e C: tipografia grande sobre verde escuro, círculos de radar girando. B: card gráfico da marca (sem foto). | fala do gancho | texto do gancho |
| 3–7 s | Gravação de tela no celular: `/alugar/boituva`, topo da página com "Aluguel em Boituva: compare antes de fechar." e a frase dos 121 anúncios. Fotos desfocadas. | "O Radar lê todo dia os anúncios de aluguel da cidade." | "121 ANÚNCIOS · 29 BAIRROS" |
| 7–11 s | Rolagem até "Alguns exemplos de hoje". Zoom no selo laranja do card do Centro ("31% abaixo do bairro") e na linha "No preço normal do bairro seria ~R$ 3.190". | "E compara cada um com o preço normal do próprio bairro." | "R$ 2.200 · NORMAL DO BAIRRO ~R$ 3.190" (no gancho B, trocar por "E TEM MAIS 14 ASSIM") |
| 11–16 s | Lista animada, um item por vez, ícones em círculo (radar, gráfico, chama), como os passos da página. | "Você vê na hora se o aluguel está caro, e os mais baratos aparecem primeiro, com o link do anúncio." | "✓ PREÇO DE CADA ALUGUEL / ✓ PREÇO NORMAL DO BAIRRO / ✓ OS MAIS BARATOS PRIMEIRO" |
| 16–20 s | Faixa laranja com o botão "VER GRÁTIS" e o logo pequeno. Seta apontando para o botão do anúncio. | "Veja a lista de Boituva grátis. Toque em saiba mais." | "VEJA A LISTA DE BOITUVA GRÁTIS" / pequeno: "7 dias grátis · sem cartão" |

- **Versão 30 s (opcional, se o `video` achar que cabe):** entre 11 e 16 s, mostrar mais dois exemplos em card gráfico: "APÊ 2 QUARTOS · RECANTO DAS PRIMAVERAS II · R$ 2.220" e "CASA 3 QUARTOS · RESIDENCIAL FACULDADE · R$ 1.900". Sem o "preço normal" desses dois (não foi conferido na página).
- **Versão 4:5:** mesmo roteiro. Texto centralizado na faixa do meio. Gravação de tela recortada no card (não no celular inteiro).
- **Cenas de IA permitidas (opcional):** abertura genérica de 1 s (pessoa olhando anúncios no celular, rua de cidade do interior de SP). Nunca gerar imóvel, print do site ou número com IA. Custo de IA: mostrar estimativa e pedir confirmação ao usuário antes.
- **Texto principal do anúncio (Facebook):**
  > Vai alugar em Boituva? O Radar compara cada aluguel com o preço normal do bairro e mostra quais estão abaixo. Hoje são 15, entre 121 anúncios. Veja a lista grátis antes de fechar contrato.
- **Título:** "Aluguel em Boituva: compare antes de fechar" · **Descrição:** "7 dias grátis, sem cartão" · **Botão:** Saiba mais.
- **Hashtags:** não usar no anúncio pago. Na eventual versão orgânica: #boituva #aluguelboituva #boituvasp #alugarcasa #apartamentoboituva

**Verba e período (decisão):**
- **O criativo novo NÃO entra na campanha atual.** A campanha atual segue como está até 12/12, com R$ 20/dia e o mesmo criativo. Motivos:
  1. O orçamento pede para não mexer e não escalar. A entrega já caiu depois da edição de 08/12, e trocar criativo agora reinicia o aprendizado de novo.
  2. A pergunta desta semana é se a **página** `/alugar/boituva` converte. Hoje ela só teve 8 visitantes. Se trocarmos criativo e página ao mesmo tempo, não dá para saber qual dos dois fez diferença.
  3. O reel novo ainda precisa passar por `video` e `qa-anuncios`. Não fica pronto com folga antes de 12/12.
- **Nova campanha de 13/12 a 19/12/2026 (7 dias), R$ 20/dia (o mesmo valor diário de hoje, sem escalar), teto de R$ 140.** Mesmo objetivo (tráfego), categoria Moradia, Boituva +17 km, só Facebook enquanto o Instagram estiver bloqueado. Um conjunto de anúncios com 3 anúncios (ganchos A, B e C), cada um com a UTM própria. Com essa verba o teste é indicativo, não estatístico: comparar CTR e cadastros por `utm_content`, sem declarar vencedor com menos de ~100 cliques por gancho.
- **Condições para ligar em 13/12 (decisão do `trafego`/`orcamento` em 12/12):**
  - Se a campanha atual chegou a ~R$ 30 com 0 cadastros vindos de `/alugar/boituva`, **não ligar** a nova até revisar a página ou a oferta (ver "Recomendações fora do briefing").
  - O fluxo `/alugar/boituva` → cadastro precisa ter sido testado com um usuário de teste, confirmando que as utm_* são gravadas.
  - Saldo: a conta tem ~R$ 117 estimados. Se a campanha atual gastar o planejado até 12/12, sobram ~R$ 30, o que não cobre R$ 140. Sem recarga, rodar R$ 15/dia pelo tempo que o saldo cobrir. [DADO A CONFIRMAR: saldo lido na conta em 12/12 e se o usuário vai recarregar]
- **Antes de subir:** conferir os números do dia em `/alugar/boituva` e regravar a tela se mudaram.

### 2. Story orgânico: sequência "Aluguel justo em Boituva" (5 quadros, Instagram) [MANUAL nos quadros 1 e 5]
- **Formato:** 5 stories em 9:16, publicados em sequência no mesmo horário. Quadros 1 (enquete) e 5 (link) precisam ser postados pelo app do Instagram; a criação entrega a arte limpa, com espaço livre onde entra a figurinha.
- **Objetivo:** cliques no link para `/alugar/boituva` e cadastros com perfil `pessoa`.
- **Público:** quem procura casa ou apê para alugar em Boituva.
- **Datas e horários:**
  - **Rodada 1: terça 15/12/2026 às 10h** (10h é o pico de terça, 4942). Escolhida porque a agenda de 09 a 14/12 já tem peças nos melhores horários (carrossel e post de aluguel em 09/12 e 10/12 às 10h, story de aluguel em 10/12 às 18h, reel em 11/12 às 10h, story em 11/12 às 12h, reel em 14/12 às 10h), e 16/12 às 10h já tem o carrossel Raio-X. Terça às 10h está livre e não repete o gancho de nenhuma peça da semana.
  - **Rodada 2: sexta 18/12/2026 às 10h** (melhor horário da semana, 6734), mesmo roteiro com os números atualizados e UTM `aluguel-boituva-1812`. Se 18/12 às 10h já estiver ocupado, usar 12h (5909).
- **Padrão de referência:** sequência gancho → prova → valor → CTA. Quadro 1 segue a **pergunta com objeção** (ref. 3); quadros 2 e 3 seguem o **card bairro + preço** (ref. 8) e a **cobertura local com número** (ref. 7); quadro 4 segue a **lista do que a pessoa vê** (ref. 6); quadro 5 segue o **CTA leve "ver grátis"** (padrão 4).

- **Quadro 1 (gancho + enquete) [MANUAL]:**
  - Texto: "VAI ALUGAR EM BOITUVA?" e, abaixo, "Antes de assinar, confira se o preço é justo."
  - Figurinha de enquete: "Você sabe o preço normal do aluguel no seu bairro?" com as opções "Sei" e "Não faço ideia".
- **Quadro 2 (prova, card):**
  - Título: "OLHA ESTE EXEMPLO"
  - Card creme com borda laranja: "APÊ 2 QUARTOS · CENTRO" / "**R$ 2.200/mês**" (laranja) / "Preço normal do bairro: ~R$ 3.190".
  - Rodapé: "Fonte: Radar Imobiliário, anúncios de aluguel ativos em Boituva em 08/12/2026." (atualizar a data e conferir o card na véspera, 14/12 e 17/12; se o card saiu da página, `[DADO A CONFIRMAR]` com outro exemplo da página)
  - Atenção: texto escuro sobre o card creme, nunca laranja sobre creme. O preço em laranja vai numa faixa verde dentro do card.
- **Quadro 3 (prova, número):**
  - Texto: "**15** ALUGUÉIS BEM ABAIXO DO PREÇO NORMAL DO BAIRRO" (15 em laranja) e, abaixo, "entre 121 anúncios em 29 bairros de Boituva".
  - Rodapé de fonte igual ao quadro 2. Números a reconferir na véspera.
- **Quadro 4 (valor):**
  - Título: "COMO O RADAR SABE"
  - Três linhas com ícone em círculo: "✓ Lê todo dia os anúncios de aluguel da cidade" / "✓ Compara cada um com o preço normal do bairro" / "✓ Mostra os mais baratos primeiro, com o link do anúncio".
- **Quadro 5 (CTA + figurinha de link) [MANUAL]:**
  - Texto: "VEJA OS ALUGUÉIS DE BOITUVA" e, abaixo, "Grátis · 7 dias · sem cartão".
  - Figurinha de link com o texto "Ver aluguéis de Boituva", apontando para o link de stories da tabela de UTMs (rodada 1: `utm_campaign=aluguel-boituva-1512`; rodada 2: `aluguel-boituva-1812`).
- **Legenda:** stories não têm legenda. Se a sequência for para os Destaques, usar o nome "Aluguel".
- **Hashtags:** opcional, uma figurinha de hashtag pequena no quadro 1: #aluguelboituva.

## Como medir
O agente `midia` acompanha, e o `orcamento` fecha:
- **Pago (nova campanha 13 a 19/12), por gancho (`utm_content`):** impressões, CTR do link, CPC, visitas reais em `/alugar/boituva` (logs, sem os IPs da Meta 2a03:2880) e cadastros com `utm_campaign=aluguel-boituva-1312`. Comparar com a campanha atual (CTR 4,2%, CPC ~R$ 0,23, 0 cadastros).
- **Taxa visita → cadastro em `/alugar/boituva`:** é a métrica principal. Regra do orçamento: com ~100 visitas ou ~R$ 30 gastos e 0 cadastros, parar e revisar página/oferta.
- **Stories (15/12 e 18/12):** visualizações do quadro 1 ao 5 (onde as pessoas saem), votos da enquete, toques no link (o Metricool não traz cliques: contar pelas visitas com `utm_medium=story` nos logs) e cadastros com `utm_campaign=aluguel-boituva-1512`/`1812`.
- **Cadastros só de clientes:** excluir contas de admin/teste da contagem.

## Recomendações fora do briefing (não são peças; não prometer nas artes)
1. **Testar na página o alerta de campo único.** Em `/alugar/boituva`, logo depois da amostra, um campo só (e-mail ou WhatsApp) com "Avisar quando sair aluguel abaixo do preço do bairro em Boituva", sem pedir conta nem perfil. Teste A/B: (A) botão atual "Ver todos grátis" → cadastro; (B) campo único de alerta. Origem: garimpo 08/12 (ref. 3, Bortolini, e ref. 4). Hipótese: o 0 de 61 pode ser fricção do cadastro, já que o CTR de 4,2% mostra interesse. **Só depois de existir no site** um briefing futuro pode usar "receba o alerta" como CTA.
2. **Segundo teste de custo baixo:** liberar "ver a lista completa" de Boituva sem login e pedir o cadastro só para ver o link do anúncio ou o mapa.
3. **Ajustar a página para o anúncio:** se o gancho B ganhar, colocar o card do exemplo no topo da página (mesma imagem do anúncio) para reforçar que a pessoa chegou no lugar certo.

## Pendências [DADO A CONFIRMAR]
- Números do dia (121 anúncios, 29 bairros, 15 oportunidades fortes, card do Centro R$ 2.200 / ~R$ 3.190): reconferir em `/alugar/boituva` antes de subir o anúncio (12/12) e na véspera de cada rodada de stories (14/12 e 17/12).
- A lista de 15 oportunidades fortes tem o apê do Centro de R$ 2.200 duas vezes (provável mesmo imóvel em dois portais). O número "15" é o que a página mostra hoje, por isso ele é usado; se a junção de anúncios repetidos mudar a contagem, usar o número novo.
- Saldo real da conta de anúncios em 12/12 e decisão de recarga (define R$ 20/dia ou R$ 15/dia na campanha nova).
- Teste do fluxo `/alugar/boituva` → cadastro com usuário de teste, confirmando a gravação das utm_*.
- UTMs usadas hoje na campanha atual (não registradas em `trafego/campanhas.md`): anotar para comparar.
- Se o Instagram for liberado para anúncios, usar a versão 4:5 também no feed do Instagram (decisão do `trafego`).
