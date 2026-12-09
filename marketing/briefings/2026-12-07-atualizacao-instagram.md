---
status: agendado-para-revisao
tema: Atualizar as peças e o conteúdo do Instagram @radar_imobiliario1
objetivo: corrigir a agenda já montada (formato, horários e ganchos repetidos), abrir conteúdo para o público final (aluguel) e gerar os primeiros cadastros no teste grátis de 7 dias
publico: público final que procura casa ou apê para alugar (principal) e investidores, corretores e imobiliárias (secundário)
periodo: 09/12/2026 a 16/12/2026
baseado_no_relatorio: relatorios/2026-12-07.md
---

# Briefing: atualização das peças e do conteúdo do Instagram

## Por que agora

**O que o relatório de 07/12 mostra:**
- A conta é nova. O primeiro post saiu em 07/12 às 11:21 ("1.275 casas à venda em Boituva"). O Metricool devolveu 0 em todas as métricas. **Não há desempenho medido.** Este briefing se baseia só nos horários do segmento e nos problemas de agenda, não em resultado de post.
- **Horários (índice relativo do Metricool, fuso de São Paulo):** 10h é o pico em todos os dias. Os melhores picos são sexta 10h (6734), quarta 10h (6506) e quinta 10h (6275). A segunda 10h marca 5528 e a terça 10h, 4942. O sábado (3409) e o domingo (2582) valem cerca de metade. A janela das 18h serve como segunda publicação do dia de terça a quinta (terça 4788, quarta 4869, quinta 5078).
- **Formato:** o story de teste em 4:5 ficou cortado e o de 9:16 ficou ok. **Todo story e todo reel sai em 9:16 (1080×1920).** Carrossel e feed saem em 4:5 (1080×1350).
- **Problemas da agenda atual:**
  1. Em 11/12, o story e o reel estão marcados para o mesmo minuto (10h).
  2. O carrossel Raio-X está no domingo 13/12, que é o dia mais fraco (2582).
  3. O carrossel (13/12) e o reel (14/12) do Raio-X repetem o mesmo gancho ("m² de R$ 3,3 mil a R$ 7,3 mil") com 24h de diferença.
  4. O post de 07/12 prometeu: "No domingo sai o ranking dos bairros". A promessa precisa ser cumprida no domingo, mesmo que a peça principal saia em outro dia.
- **Desalinhamento com a marca:** `marca.md` define o público final (aluguel) como cerca de 70% do Instagram. Hoje 100% da agenda fala de venda. Este briefing coloca as primeiras peças de aluguel. O equilíbrio completo fica para a próxima semana.

**Dados do produto usados.** Todos vêm da coleta de 3/12/2026, com anúncios ativos em Boituva:
- Venda (casas): 1.275 anúncios. Preço típico (mediana) de R$ 930 mil. m² típico de R$ 5.556.
  - Bairros com m² mais barato: Residencial Água Branca R$ 3.333, Parque Residencial Esplanada R$ 3.435 e Centro R$ 3.583.
  - Bairros com m² mais caro: Portal das Estrelas III R$ 7.296, Loteamento Reserva dos Ipês R$ 6.603 e Portal Ville Jardins R$ 6.410.
  - 131 casas baixaram o preço. O corte típico (mediana) foi de 6,1%.
  - R$ 7.296 dividido por R$ 3.333 dá 2,19, então o m² mais caro custa "mais que o dobro" do mais barato.
- Aluguel (consulta no histórico de aluguel da coleta de 3/12, anúncios ativos em Boituva): 44 apartamentos e 74 casas para alugar.
  - Apartamentos: aluguel típico de R$ 2.500 no geral. Por quartos: 1 quarto R$ 1.730 (10 anúncios), 2 quartos R$ 2.500 (29 anúncios) e 3 quartos R$ 3.500 (5 anúncios).
  - Apartamentos por bairro, só onde há 8 anúncios ou mais: Centro R$ 2.100 (9), Portal Ville Azaleia R$ 2.500 (10) e Recanto das Primaveras II R$ 3.350 (8).
  - Casas: 2 quartos R$ 2.500 (11 anúncios) e 3 quartos R$ 6.500 (34 anúncios).
  - **A amostra é pequena.** Sempre escreva "nos anúncios que o Radar acompanha em Boituva". Nunca escreva "o aluguel de Boituva é".
- Os "descontos" de 60% ou mais no histórico vêm da área do terreno usada no lugar da área construída. **Não use nenhum deles.**

## Regras para a criação (valem para todas as peças)
- **Canva:**
  - Stories e reels: use o design "Radar - Stories e Reels verticais (Raio-X Boituva)", em 9:16. Não reaproveite nenhuma página 4:5 em story.
  - Carrosséis e feed: use o design do carrossel 4:5. Para as peças novas, duplique as páginas e troque o conteúdo.
- **Visual (`marca.md`):** fundo verde escuro `#093007`, texto branco e números ou CTA em laranja `#F78524`, com no máximo 2 elementos laranja por quadro. Títulos em Montserrat ExtraBold, em caixa alta. Use o logo pequeno, no canto ou no rodapé.
- **Margem segura em 9:16:** deixe livres os 250 px de cima e os 250 px de baixo. Os botões do Instagram cobrem essas áreas.
- **Fonte em toda peça com dado:** coloque um rodapé pequeno com "Fonte: Radar Imobiliário, anúncios ativos em 3/12/2026".
- **Linguagem:**
  - Peças de aluguel (público final): não use "mediana", "liquidez" nem "m²". Use "preço normal do bairro", "aluguel típico" e "bairro com muita procura".
  - Peças de venda podem usar m². Mesmo nelas, prefira "preço típico" a "mediana".
- **Proibido:** "garantido", "sem risco", "ficar rico", promessa de retorno e nome de portal ou concorrente.
- **Links (sempre o do público da peça):**
  - Público final: `https://radar-imobiliario-726278936008.us-central1.run.app/entrar?perfil=pessoa`
  - Investidores: `...?perfil=investidor`
  - Corretores: `...?perfil=corretor`
  - Para medir cliques, acrescente `&utm_source=instagram&utm_medium=<story|bio>&utm_campaign=<id-da-peça>`. [DADO A CONFIRMAR: o site preserva os parâmetros UTM no cadastro?]
- **Publicação manual:** a API não publica figurinhas interativas (enquete, caixa de perguntas, link). As peças ou quadros marcados **[MANUAL]** precisam ser postados pelo app do Instagram, no horário indicado. A criação entrega a arte limpa, sem a figurinha desenhada, e deixa espaço livre onde ela vai entrar.

## Resumo da agenda nova

| # | Data/hora | Formato | Série / público | Situação |
|---|---|---|---|---|
| 1 | qua 09/12 10h | Carrossel 4:5 (5 lâminas) | Aluguel / público final | **NOVA** |
| 2 | qua 09/12 18h | Story 9:16 (3 quadros) | Venda + segmentação | **REFAZER** (já agendado, refazer em 9:16 e diferenciar do post de 07/12) |
| 3 | qui 10/12 10h | Post feed 4:5 | Achado da Semana / público final | **NOVA** (depende de dado) |
| 4 | qui 10/12 18h | Story 9:16 (3 quadros) [MANUAL] | Aluguel / público final | **NOVA** |
| 5 | sex 11/12 10h | Reel 9:16 | Baixou o Preço / investidor e corretor | **MANTER** (só conferir 9:16 e texto) |
| 6 | sex 11/12 12h | Story 9:16 (2 quadros) | Baixou o Preço | **REALOCAR** de 10h para 12h e refazer em 9:16 |
| 7 | dom 13/12 10h | Story 9:16 (3 quadros) | Raio-X do Bairro (cumpre a promessa do domingo) | **REFAZER e REALOCAR** (era a capa do carrossel às 10h15) |
| 8 | seg 14/12 10h | Reel 9:16 | Raio-X do Bairro / investidor e corretor | **DIFERENCIAR** o gancho |
| 9 | qua 16/12 10h | Carrossel 4:5 (6 páginas) | Raio-X do Bairro / investidor e corretor | **REALOCAR** de dom 13/12 para qua 16/12 e **DIFERENCIAR** o gancho |
| - | a definir | Reel 9:16 | Vida de Corretor | **PENDÊNCIA DO USUÁRIO** (gravação) |

**Agendamento:** a criação entrega as artes, e o agente `midia` ou o usuário ajusta o Metricool.
- Mover o story de 11/12 para 12h.
- Mover o carrossel de 13/12 para 16/12 10h.
- Mover o story de 13/12 de 10h15 para 10h.
- Incluir as peças novas 1, 3 e 9 (a 9 é a mudança de data do carrossel).
- As peças 4 e os quadros [MANUAL] ficam fora do Metricool.

---

## Peças

### 1. Carrossel NOVO: "Quanto custa alugar em Boituva" (qua 09/12 10h)
- **Formato:** carrossel de 5 lâminas em 4:5. Duplique o design do carrossel.
- **Objetivo:** primeira peça para o público principal (aluguel). Gerar salvamentos e cadastros com o perfil `pessoa`.
- **Público:** quem procura apê ou casa para alugar em Boituva.
- **Lâmina 1 (gancho):** "VAI ALUGAR EM BOITUVA?" e, abaixo, "Veja quanto está o aluguel antes de fechar negócio". Use o ícone de radar.
- **Lâmina 2 (prova):** "APARTAMENTO, ALUGUEL TÍPICO" com três linhas:
  - "1 quarto: **R$ 1.730**"
  - "2 quartos: **R$ 2.500**"
  - "3 quartos: **R$ 3.500**"
  - Rodapé: "Nos 44 apartamentos para alugar que o Radar acompanha em Boituva."
- **Lâmina 3 (prova por bairro):** "O BAIRRO MUDA O PREÇO". Apartamento, aluguel típico:
  - "Centro: **R$ 2.100**"
  - "Portal Ville Azaleia: R$ 2.500"
  - "Recanto das Primaveras II: R$ 3.350"
  - Só o primeiro valor em laranja.
- **Lâmina 4 (valor):** "PREÇO ACIMA DO NORMAL DO BAIRRO? AGORA VOCÊ SABE." e, abaixo, "O Radar compara cada anúncio com o preço normal do bairro e avisa quando aparece imóvel novo."
- **Lâmina 5 (CTA):** "TESTE 7 DIAS GRÁTIS" com faixa laranja e, abaixo, "Link na bio". Use o logo completo.
- **Legenda:**
  > Vai alugar em Boituva? Antes de assinar o contrato, veja o preço normal.
  > Nos anúncios que o Radar acompanha, um apê de 2 quartos sai por volta de R$ 2.500. No Centro, o típico é R$ 2.100.
  > Salve este post para comparar quando for visitar.
  > Qual bairro você quer que a gente mostre na próxima? Comenta aí.
  > Teste o Radar 7 dias grátis: link na bio.
  > Fonte: Radar Imobiliário, anúncios ativos em 3/12/2026.
- **CTA:** salvar, comentar o bairro e acessar o link na bio. O link da bio vira o de `perfil=pessoa` com `utm_medium=bio&utm_campaign=aluguel-boituva-0912`.
- **Hashtags:** #boituva #aluguelboituva #apartamentoboituva #alugarcasa #boituvasp #regiaodesorocaba #imoveisboituva

### 2. Story REFEITO: "1.275 casas à venda" (qua 09/12 18h)
- **O que muda:** a arte atual repete o post de 07/12 e não está confirmada em 9:16. Refaça em 9:16 e acrescente um segundo dado e uma enquete. A enquete separa quem compra de quem aluga, e essa resposta guia os próximos conteúdos.
- **Objetivo:** reforçar o post de 07/12 para quem não viu e coletar o perfil da audiência.
- **Público:** misto.
- **Quadro 1 (gancho e prova; via Metricool, no slot já agendado):** "**1.275** CASAS À VENDA EM BOITUVA" e, abaixo, "Preço típico: **R$ 930 mil**". No rodapé, a fonte.
- **Quadro 2 (valor; via Metricool, 18h01):** "Para quem vai alugar: hoje às 10h mostramos quanto custa um apê em Boituva. Está no nosso feed." Mostre uma miniatura da lâmina 1 da peça 1.
- **Quadro 3 (CTA) [MANUAL, 18h05]:** "E VOCÊ, ESTÁ PROCURANDO PARA…" com a figurinha de enquete "Comprar / Alugar". Deixe o terço do meio livre para a figurinha.
- **Legenda/hashtags:** não se aplica (story).

### 3. Post NOVO: Achado da Semana (qui 10/12 10h)
- **Formato:** post de feed com imagem única em 4:5, ou 2 lâminas se houver foto própria liberada.
- **Objetivo:** mostrar o produto funcionando em um caso concreto. Inaugura a série Achado da Semana voltada ao público final.
- **Público:** quem procura apê para alugar.
- **Dado necessário:** 1 apartamento para alugar em Boituva que o app aponte abaixo do preço normal do bairro. Informe bairro, quartos, aluguel pedido e preço normal do bairro. Todos os valores estão como [DADO A CONFIRMAR]: devem ser tirados do app pelo usuário, e a criação não pode preencher nada. **Não use foto do anúncio**, porque é de terceiro. Use o card gráfico da marca.
- **Texto da arte:**
  - "ACHADO DA SEMANA" em faixa laranja.
  - "Apê de [DADO A CONFIRMAR] quartos, [DADO A CONFIRMAR bairro]"
  - "Pedido: **R$ [DADO A CONFIRMAR]**/mês"
  - "Preço normal do bairro: R$ [DADO A CONFIRMAR]"
  - "Fonte: Radar Imobiliário, [DADO A CONFIRMAR data da coleta]"
- **Legenda:**
  > Achado da Semana: um apê em [DADO A CONFIRMAR bairro] anunciado abaixo do preço normal do bairro.
  > O Radar compara cada anúncio com os vizinhos e mostra quando o preço foge do normal. Visite e confira o imóvel antes de fechar.
  > Quer receber alertas assim? Teste 7 dias grátis: link na bio.
- **CTA:** link na bio (`perfil=pessoa`, `utm_campaign=achado-1012`).
- **Hashtags:** #boituva #aluguelboituva #achadodasemana #apartamentoboituva #boituvasp
- **Se o dado não estiver confirmado até 09/12 às 18h:** não publique. O slot fica vazio e a peça vai para a próxima quinta.

### 4. Story NOVO: "Não pague acima do que vale o bairro" (qui 10/12 18h) [MANUAL]
- **Formato:** sequência de 3 stories em 9:16. Precisa de publicação manual por causa da caixa de perguntas e da figurinha de link.
- **Objetivo:** conversa com o público final e cadastros pelo link direto.
- **Público:** quem procura imóvel para alugar.
- **Quadro 1 (gancho):** "VOCÊ SABE SE O ALUGUEL QUE TE PEDIRAM É JUSTO?"
- **Quadro 2 (prova):** "Em Boituva, apê de 2 quartos: aluguel típico de **R$ 2.500**." Rodapé: "29 anúncios acompanhados pelo Radar, 3/12/2026."
- **Quadro 3 (CTA):** "MANDA O BAIRRO E A GENTE TE MOSTRA O PREÇO NORMAL" com caixa de perguntas ("Qual bairro?") e, abaixo, a figurinha de link "Teste 7 dias grátis" (`perfil=pessoa&utm_source=instagram&utm_medium=story&utm_campaign=caixa-1012`).
- **Atenção:** as respostas da caixa só podem ser dadas com dado real do app. Se o bairro tiver poucos anúncios, responda que ainda não há dado suficiente.

### 5. Reel MANTIDO: Baixou o Preço (sex 11/12 10h)
- **O que muda:** nada no horário, porque é o melhor slot da semana (6734). A criação só confere:
  1. se o vídeo está em 9:16 e respeita a margem segura;
  2. se os números são exatamente "131 casas" e "corte típico de 6,1%";
  3. se não há promessa de ganho;
  4. se o rodapé traz a fonte.
- **Público:** investidores e corretores.
- **Texto principal:** "**131** CASAS BAIXARAM O PREÇO EM BOITUVA" e "Corte típico: **6,1%**".
- **Legenda (revisar a atual para ficar assim):**
  > 131 casas à venda em Boituva baixaram o preço na última coleta do Radar, com corte típico de 6,1%.
  > Quem acompanha a queda negocia com mais informação.
  > Corretor ou investidor? Teste 7 dias grátis: link na bio.
  > Fonte: Radar Imobiliário, anúncios ativos em 3/12/2026.
- **CTA:** link na bio. Neste dia, a bio usa `perfil=investidor`. [DADO A CONFIRMAR: o usuário topa trocar o link da bio por dia? Se não topar, mantenha o `perfil=pessoa` na bio e coloque o link de investidor só nos stories.]
- **Hashtags:** #boituva #imoveisboituva #investimentoimobiliario #corretordeimoveis #mercadoimobiliario #regiaodesorocaba

### 6. Story REALOCADO: "131 casas baixaram o preço" (sex 11/12, de 10h para 12h)
- **O que muda:**
  - Sai das 10h, onde colidia com o reel, e vai para as 12h (índice 5909 na sexta).
  - Refaça em 9:16.
  - O story passa a levar o público até o reel, em vez de competir com ele.
- **Quadro 1 (gancho e prova; via Metricool, 12h):** "**131** CASAS BAIXARAM O PREÇO" e "em Boituva, corte típico de 6,1%".
- **Quadro 2 (CTA; via Metricool, 12h01):** "Veja quais bairros no vídeo de hoje" com uma seta para baixo e a capa do reel. Se o usuário quiser compartilhar o reel no story pelo app, esse quadro vira [MANUAL].
- **Público:** investidores e corretores.

### 7. Story REFEITO: "O ranking saiu" (dom 13/12 10h)
- **O que muda:**
  - Antes era a capa do carrossel às 10h15. O carrossel saiu do domingo, então este story passa a ser a entrega da promessa do post de 07/12 ("No domingo sai o ranking dos bairros").
  - Vai para 10h, o pico do domingo.
  - Refaça em 9:16, a partir do design vertical do Raio-X.
- **Objetivo:** cumprir a promessa no domingo sem gastar a peça principal no dia mais fraco.
- **Público:** investidores e corretores, e curiosos.
- **Quadro 1 (gancho):** "PROMETEMOS, TÁ AQUI: O RANKING DOS BAIRROS DE BOITUVA"
- **Quadro 2 (prova):** "ONDE O m² DA CASA É MAIS BARATO" com três linhas:
  - "1. Residencial Água Branca: **R$ 3.333**"
  - "2. Parque Residencial Esplanada: R$ 3.435"
  - "3. Centro: R$ 3.583"
- **Quadro 3 (CTA):** "E o mais caro? Amanhã às 10h, no vídeo." Via Metricool, sem figurinha. Opcional [MANUAL]: figurinha de enquete "Você chutaria qual bairro? / Portal das Estrelas III / Outro".
- **Atenção:** **não** mostre os bairros caros nem a faixa "de R$ 3,3 mil a R$ 7,3 mil" aqui. Eles são o gancho do reel.

### 8. Reel DIFERENCIADO: Raio-X do Bairro (seg 14/12 10h)
- **O que muda:** o gancho deixa de ser a faixa "m² de R$ 3,3 mil a R$ 7,3 mil", que o carrossel também usava, e passa a ser o **contraste**. Formato 9:16, horário mantido (5528).
- **Objetivo:** alcance fora da base, porque o reel aparece para quem não segue o perfil.
- **Público:** investidores, corretores e imobiliárias.
- **Roteiro quadro a quadro:**
  - Q1 (0 a 2 s, gancho): "NA MESMA CIDADE, O m² CUSTA MAIS QUE O DOBRO"
  - Q2 (2 a 5 s): "Residencial Água Branca: **R$ 3.333**/m²"
  - Q3 (5 a 8 s): "Portal das Estrelas III: **R$ 7.296**/m²"
  - Q4 (8 a 11 s): "O típico de Boituva: R$ 5.556/m²"
  - Q5 (11 a 14 s, valor): "Saber onde o preço está fora do normal muda a negociação."
  - Q6 (14 a 16 s, CTA): "Raio-X completo na quarta. Teste 7 dias grátis: link na bio."
- **Legenda:**
  > Em Boituva, o m² da casa vai de R$ 3.333 no Residencial Água Branca a R$ 7.296 no Portal das Estrelas III. Mais que o dobro, na mesma cidade.
  > Na quarta sai o Raio-X completo com os 6 bairros. Ative as notificações.
  > Qual bairro você quer ver no próximo Raio-X? Comenta aí.
  > Fonte: Radar Imobiliário, anúncios ativos em 3/12/2026.
- **CTA:** comentar o bairro e acessar o link na bio.
- **Hashtags:** #boituva #imoveisboituva #raioxdobairro #mercadoimobiliario #corretordeimoveis #investimentoimobiliario #regiaodesorocaba

### 9. Carrossel REALOCADO e DIFERENCIADO: Raio-X Boituva (qua 16/12 10h)
- **O que muda:**
  - Sai do domingo 13/12 (2582) e vai para a quarta 16/12 10h (6506), 48h depois do reel.
  - Continua com 6 páginas em 4:5.
  - O gancho passa a ser **guia para salvar**, em vez da faixa de preço.
- **Objetivo:** ser a peça de referência, para salvar e compartilhar.
- **Público:** investidores, corretores e imobiliárias.
- **Página 1 (capa):** "RAIO-X BOITUVA: O GUIA DO m² POR BAIRRO" e "Salve para consultar antes de comprar". Use o logo completo.
- **Página 2:** "O RETRATO DA CIDADE" com:
  - "**1.275** casas à venda"
  - "Preço típico: R$ 930 mil"
  - "m² típico: R$ 5.556"
- **Página 3:** "m² MAIS BARATO":
  - "Residencial Água Branca: **R$ 3.333**"
  - "Parque Residencial Esplanada: R$ 3.435"
  - "Centro: R$ 3.583"
- **Página 4:** "m² MAIS CARO":
  - "Portal das Estrelas III: **R$ 7.296**"
  - "Loteamento Reserva dos Ipês: R$ 6.603"
  - "Portal Ville Jardins: R$ 6.410"
- **Página 5 (valor):** "PREÇO DE m² NÃO É TUDO" e "Localização, tamanho e estado do imóvel mudam a conta. O Radar mostra onde o anúncio foge do normal do bairro."
- **Página 6 (CTA):** "TESTE 7 DIAS GRÁTIS", "Link na bio" e "Qual bairro entra no próximo Raio-X?"
- **Legenda:**
  > Raio-X Boituva: o guia do m² das casas por bairro.
  > 1.275 casas à venda, preço típico de R$ 930 mil e m² típico de R$ 5.556.
  > Salve para consultar antes de visitar um imóvel.
  > Comenta o bairro que você quer no próximo Raio-X.
  > Fonte: Radar Imobiliário, anúncios ativos em 3/12/2026.
- **CTA:** salvar, comentar e acessar o link na bio.
- **Hashtags:** #boituva #imoveisboituva #raioxdobairro #mercadoimobiliario #investimentoimobiliario #corretordeimoveis #regiaodesorocaba
- **Story de apoio (opcional, qua 16/12 18h) [MANUAL]:** compartilhamento do carrossel no story, com o texto "Salvou?" e uma seta.

### 10. Reel Vida de Corretor: PENDÊNCIA DO USUÁRIO
- Depende de gravação real (bastidor de visita, corretor usando o app). **A criação não deve produzir nem simular este vídeo.**
- Quando houver material, encaixe em uma **terça ou quinta às 10h**. Não use a sexta, que já tem o reel Baixou o Preço.

---

## O que **não** fazer nesta semana
- Não repetir "m² de R$ 3,3 mil a R$ 7,3 mil" em duas peças.
- Não publicar story em 4:5.
- Não colocar duas publicações no mesmo minuto.
- Não usar nenhum desconto acima de 60% do histórico (é artefato de área).
- Não citar o portal de origem dos anúncios.

## Pendências
1. **Achado da Semana (peça 3):** o usuário precisa escolher no app o apartamento e informar bairro, quartos, aluguel pedido e preço normal do bairro até 09/12 às 18h. [DADO A CONFIRMAR]
2. **Publicação manual:** a enquete do story 2 (quadro 3), a sequência completa do story 4 e os opcionais dos stories 6, 7 e 9.
3. **Vida de Corretor:** gravação pelo usuário.
4. **UTM:** confirmar se o site preserva os parâmetros UTM no cadastro e se a bio pode trocar o link por dia (peça 5).
5. **Metricool:** confirmar que a coleta voltou após a reconexão de 07/12. Confirmar também se os stories de 12:01 e 13:35 de 07/12 saíram duplicados (relatório de 07/12).
6. **Próxima semana:** subir o conteúdo de aluguel para perto dos 70% definidos em `marca.md`. Nesta semana, só as peças 1, 3 e 4 são de aluguel.

## Como medir
O agente `midia` deve medir no relatório de 14/12, e no de 21/12 para a peça 9:
- **Story 2:** resultado da enquete Comprar/Alugar, em votos e percentual. É a primeira medida do perfil da audiência.
- **Stories (todas as sequências):** visualizações por quadro e saídas por quadro. Comparar quadro 1 com quadro 3 dá a retenção. Compare também a 18h de quarta e quinta com a 12h de sexta e a 10h de domingo.
- **Carrossel 1 (aluguel) contra carrossel 9 (venda):** alcance, salvamentos, compartilhamentos e comentários. Primeira comparação entre os dois públicos.
- **Reels 5 e 8:** reproduções, tempo médio assistido e alcance de não seguidores.
- **Cadastros por segmento** (`/admin` ou `python -m app.admin listar --segmento <perfil>`): `pessoa` contra `investidor`/`corretor` entre 09/12 e 16/12, e cliques por `utm_campaign`, se o UTM for confirmado.
- **Story 4:** número de respostas na caixa de perguntas e bairros mais pedidos, que viram pauta dos próximos Raio-X e Achados.
- **Seguidores ganhos por dia:** para checar se o fim de semana rende mesmo cerca de metade nesta conta.
