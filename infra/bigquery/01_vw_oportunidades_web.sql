-- ─────────────────────────────────────────────────────────────────────────────
-- vw_oportunidades_web — lógica de oportunidades do Radar (fonte única)
--
-- Lê raw_olx_historico (todos os portais; coluna `fonte` diferencia) e calcula
-- preço/m², mediana da região, desconto, duplicados, sinais de negociação,
-- score e classificação.
--
-- ⚠️ Este arquivo é a ÚNICA definição da lógica. O backend em modo local
-- (RADAR_FONTE_DADOS=local) traduz este mesmo SQL para DuckDB com sqlglot —
-- então use apenas SQL do BigQuery que o sqlglot traduz (testado em
-- backend/tests/test_local_db.py).
--
-- Ordem de execução no BigQuery:
--   1. este arquivo (cria/atualiza a view)
--   2. 02_materializar_oportunidades.sql (congela em tb_oportunidades_web)
--
-- ── Regras ───────────────────────────────────────────────────────────────────
-- Região de comparação: cidade + tipo + bairro quando o bairro tem ≥ 5
--   anúncios; senão cidade + tipo. Mediana (não média) para resistir a outliers.
-- Anúncios agrupados: mesmo imóvel em mais de um anúncio (OLX + VivaReal, ou
--   corretores diferentes) vira UMA linha. Chave: finalidade, cidade, tipo,
--   bairro, área (m² inteiro), quartos, banheiros, vagas e preço exato (sem
--   bairro, não agrupa). Fica o anúncio mais completo (com data de publicação,
--   descrição, mais fotos); do grupo vêm coordenadas, a data mais antiga e a
--   maior queda de preço. qtd_anuncios_agrupados, portais e urls_anuncios
--   registram o que foi juntado.
-- Similares: mesma chave SEM o preço — o mesmo tipo de imóvel anunciado a
--   preços diferentes (possivel_duplicado / menor preço entre similares).
-- Faixas plausíveis de área e preço/m² descartam dados corrompidos.
-- Score (0–100):
--   preço        até 45  desconto vs. mediana, saturando em 40%
--   queda        até 15  queda de preço anunciada, saturando em 20%
--   tempo        até  5  dias anunciado, saturando em 180 (desconhecido: 2)
--   liquidez     até 10  termômetro do bairro (vw_liquidez_bairros):
--                        Quente 10 · Morno 6 · Frio 2 · sem amostra 4
--   dados        até 15  comparação por bairro (8) + ≥5 fotos (4) + quartos (3)
--   duplicidade  até 10  menor preço entre similares 10 · único 7 · mais caro 0
-- Venda e aluguel são comparados só entre si (aluguel = valor mensal).
-- Rentabilidade (imóveis à venda): área × mediana do aluguel/m² do bairro
--   (≥ 5 aluguéis; senão da cidade) × 12 ÷ preço. Fica NULL fora de 2–12% a.a.,
--   acima de 1.000 m² ou quando o preço/m² está > 60% abaixo da região.
-- rentabilidade_regiao_pct: aluguel/m² × 12 ÷ mediana da venda/m² da região.
-- Classificação: desconto ≤ 0 → "Sem oportunidade"; senão score ≥ 65 forte,
--   ≥ 45 média, abaixo disso fraca.
-- ─────────────────────────────────────────────────────────────────────────────

CREATE OR REPLACE VIEW `radar-imobiliario.real_estate.vw_oportunidades_web` AS
-- 1ª coleta de cada portal (ver vw_liquidez_bairros): sem data de publicação,
-- anúncio já no ar na estreia tem tempo de anúncio desconhecido.
WITH estreias AS (
  SELECT fonte, finalidade, cidade, tipo_imovel, MIN(data_primeira_captura) AS estreia_fonte
  FROM `radar-imobiliario.real_estate.raw_olx_historico`
  GROUP BY fonte, finalidade, cidade, tipo_imovel
),

anuncios AS (
  SELECT
    id_imovel,
    titulo,
    -- coletas antigas gravaram o menu/banner da OLX como descrição; o menu
    -- contém "Aluguel" e derrubava o anúncio no filtro de aluguel do app
    IF(REGEXP_CONTAINS(LOWER(descricao), r'ir para o menu principal|ir para o conte|cons[oó]rcio f[aá]cil'),
       NULL, descricao) AS descricao,
    LOWER(TRIM(tipo_imovel)) AS tipo_imovel,
    IF(LOWER(TRIM(finalidade)) = 'aluguel', 'aluguel', 'venda') AS finalidade,
    preco_anunciado,
    preco_anterior,
    condominio,
    iptu,
    area_total_m2,
    quartos,
    banheiros,
    vagas_garagem,
    -- coletas antigas gravaram o título no lugar do bairro ("Terreno à venda")
    IF(REGEXP_CONTAINS(LOWER(bairro), r'(à|a) venda|para venda|dormit|quartos?\b|^casa |^terreno'),
       NULL, NULLIF(TRIM(bairro), '')) AS bairro,
    TRIM(cidade) AS cidade,
    estado,
    endereco_texto,
    latitude,
    longitude,
    anunciante,
    fonte,
    url_anuncio,
    imagem_principal_url,
    imagens_urls,
    qtd_imagens,
    data_coleta,
    data_publicacao,
    data_primeira_captura,
    data_ultima_captura,
    preco_anunciado / area_total_m2 AS preco_m2,
    IF(data_publicacao IS NULL AND data_primeira_captura <= DATE_ADD(estreia_fonte, INTERVAL 7 DAY), NULL,
       COALESCE(data_publicacao, data_primeira_captura, data_coleta)) AS data_referencia
  FROM `radar-imobiliario.real_estate.raw_olx_historico`
  LEFT JOIN estreias USING (fonte, finalidade, cidade, tipo_imovel)
  WHERE ativo = TRUE
    AND preco_anunciado > 0
    AND area_total_m2 > 0
    -- Faixas plausíveis (mesmas de pipelines/radar_pipeline/comum/validacao.py).
    -- Protegem contra dados legados com área lida errado ("1.200 m²" → 1,2).
    AND (
      -- aluguel: valor mensal
      (LOWER(TRIM(finalidade)) = 'aluguel'
        AND area_total_m2 BETWEEN 15 AND 10000
        AND preco_anunciado / area_total_m2 BETWEEN 1 AND 500)
      OR (LOWER(TRIM(finalidade)) != 'aluguel' AND LOWER(TRIM(tipo_imovel)) = 'terreno'
        AND area_total_m2 BETWEEN 40 AND 5000000
        AND preco_anunciado / area_total_m2 BETWEEN 2 AND 30000)
      OR (LOWER(TRIM(finalidade)) != 'aluguel' AND LOWER(TRIM(tipo_imovel)) != 'terreno'
        AND area_total_m2 BETWEEN 20 AND 10000
        AND preco_anunciado / area_total_m2 BETWEEN 150 AND 60000)
    )
  QUALIFY ROW_NUMBER() OVER (PARTITION BY id_imovel ORDER BY data_ultima_captura DESC) = 1
),

-- Mesmo imóvel em vários anúncios → um grupo (regra no cabeçalho).
agrupados AS (
  SELECT
    *,
    ROW_NUMBER() OVER (
      PARTITION BY grupo_anuncio
      ORDER BY IF(data_publicacao IS NULL, 1, 0), IF(descricao IS NULL, 1, 0),
               IFNULL(qtd_imagens, 0) DESC, data_primeira_captura, id_imovel
    ) AS ordem_no_grupo,
    ROW_NUMBER() OVER (
      PARTITION BY grupo_anuncio
      ORDER BY IF(latitude IS NULL, 1, 0), IF(fonte = 'vivareal_playwright', 0, 1), id_imovel
    ) AS ordem_coordenada
  FROM (
    SELECT
      *,
      IF(bairro IS NULL, id_imovel, CONCAT(
        finalidade, '|', cidade, '|', tipo_imovel, '|', LOWER(bairro), '|',
        CAST(CAST(ROUND(area_total_m2) AS INT64) AS STRING), '|',
        IFNULL(CAST(quartos AS STRING), ''), '|',
        IFNULL(CAST(banheiros AS STRING), ''), '|',
        IFNULL(CAST(vagas_garagem AS STRING), ''), '|',
        CAST(CAST(ROUND(preco_anunciado) AS INT64) AS STRING)
      )) AS grupo_anuncio
    FROM anuncios
  ) a
),

grupos AS (
  SELECT
    grupo_anuncio,
    COUNT(*) AS qtd_anuncios_agrupados,
    ARRAY_TO_STRING([
      IF(COUNTIF(fonte = 'olx_playwright') > 0, 'OLX', NULL),
      IF(COUNTIF(fonte = 'vivareal_playwright') > 0, 'VivaReal', NULL),
      IF(COUNTIF(fonte NOT IN ('olx_playwright', 'vivareal_playwright')) > 0, 'outros', NULL)
    ], ', ') AS portais,
    STRING_AGG(url_anuncio, ' ' ORDER BY ordem_no_grupo) AS urls_anuncios,
    MIN(data_referencia) AS data_referencia_grupo,
    MAX(IF(preco_anterior > preco_anunciado, preco_anterior, NULL)) AS preco_anterior_grupo,
    MAX(IF(ordem_coordenada = 1, latitude, NULL)) AS latitude_grupo,
    MAX(IF(ordem_coordenada = 1, longitude, NULL)) AS longitude_grupo
  FROM agrupados
  GROUP BY grupo_anuncio
),

base AS (
  SELECT
    a.id_imovel, a.titulo, a.descricao, a.tipo_imovel, a.finalidade, a.preco_anunciado,
    COALESCE(g.preco_anterior_grupo, a.preco_anterior) AS preco_anterior,
    a.condominio, a.iptu, a.area_total_m2, a.quartos, a.banheiros, a.vagas_garagem,
    a.bairro, a.cidade, a.estado, a.endereco_texto,
    IF(a.latitude IS NULL, g.latitude_grupo, a.latitude) AS latitude,
    IF(a.latitude IS NULL, g.longitude_grupo, a.longitude) AS longitude,
    a.anunciante, a.fonte, a.url_anuncio, a.imagem_principal_url, a.imagens_urls, a.qtd_imagens,
    a.data_coleta, a.data_publicacao, a.data_primeira_captura, a.data_ultima_captura,
    a.preco_m2,
    g.data_referencia_grupo AS data_referencia,
    g.qtd_anuncios_agrupados, g.portais, g.urls_anuncios
  FROM agrupados a
  JOIN grupos g USING (grupo_anuncio)
  WHERE a.ordem_no_grupo = 1
),

regiao AS (
  SELECT
    *,
    COUNT(*) OVER (PARTITION BY finalidade, cidade, tipo_imovel, bairro) AS n_bairro,
    PERCENTILE_CONT(preco_m2, 0.5) OVER (PARTITION BY finalidade, cidade, tipo_imovel, bairro) AS mediana_bairro,
    COUNT(*) OVER (PARTITION BY finalidade, cidade, tipo_imovel) AS n_cidade,
    PERCENTILE_CONT(preco_m2, 0.5) OVER (PARTITION BY finalidade, cidade, tipo_imovel) AS mediana_cidade,
    CONCAT(
      finalidade, '|', cidade, '|', tipo_imovel, '|', IFNULL(LOWER(bairro), ''), '|',
      CAST(CAST(ROUND(area_total_m2) AS INT64) AS STRING), '|',
      IFNULL(CAST(quartos AS STRING), ''), '|',
      IFNULL(CAST(banheiros AS STRING), ''), '|',
      IFNULL(CAST(vagas_garagem AS STRING), '')
    ) AS chave_similaridade
  FROM base
),

-- Mediana do aluguel/m² por bairro e por cidade, para estimar a rentabilidade
-- de cada imóvel à venda (aluguel estimado × 12 ÷ preço).
ref_aluguel_bairro AS (
  SELECT DISTINCT cidade, tipo_imovel, bairro, mediana_bairro AS aluguel_m2_bairro, n_bairro AS n_aluguel_bairro
  FROM regiao WHERE finalidade = 'aluguel' AND bairro IS NOT NULL
),
ref_aluguel_cidade AS (
  SELECT DISTINCT cidade, tipo_imovel, mediana_cidade AS aluguel_m2_cidade, n_cidade AS n_aluguel_cidade
  FROM regiao WHERE finalidade = 'aluguel'
),

comparado AS (
  SELECT
    r.*,
    CASE
      WHEN r.finalidade != 'venda' THEN NULL
      WHEN ab.n_aluguel_bairro >= 5 THEN ab.aluguel_m2_bairro
      WHEN ac.n_aluguel_cidade >= 5 THEN ac.aluguel_m2_cidade
    END AS aluguel_m2_referencia,
    CASE
      WHEN r.finalidade != 'venda' THEN NULL
      WHEN ab.n_aluguel_bairro >= 5 THEN 'bairro'
      WHEN ac.n_aluguel_cidade >= 5 THEN 'cidade'
    END AS criterio_aluguel,
    lq.termometro AS termometro_bairro,
    lq.indice_aquecimento AS indice_aquecimento_bairro,
    lq.idade_mediana_estoque AS idade_estoque_bairro,
    lq.tempo_mediano_ate_sair AS tempo_ate_sair_bairro,
    lq.metodo AS metodo_liquidez,
    IF(r.bairro IS NOT NULL AND r.n_bairro >= 5, r.mediana_bairro, r.mediana_cidade) AS mediana_preco_m2_regiao,
    IF(r.bairro IS NOT NULL AND r.n_bairro >= 5, 'bairro', 'cidade') AS criterio_comparacao,
    IF(r.bairro IS NOT NULL AND r.n_bairro >= 5, r.n_bairro, r.n_cidade) AS qtd_imoveis_regiao,
    COUNT(*) OVER (PARTITION BY r.chave_similaridade) AS qtd_anuncios_similares,
    MIN(r.preco_anunciado) OVER (PARTITION BY r.chave_similaridade) AS menor_preco_grupo
  FROM regiao r
  LEFT JOIN `radar-imobiliario.real_estate.vw_liquidez_bairros` lq
    ON lq.nivel = 'bairro' AND lq.finalidade = r.finalidade AND lq.cidade = r.cidade
   AND lq.tipo_imovel = r.tipo_imovel AND lq.bairro = r.bairro
  LEFT JOIN ref_aluguel_bairro ab
    ON ab.cidade = r.cidade AND ab.tipo_imovel = r.tipo_imovel AND ab.bairro = r.bairro
  LEFT JOIN ref_aluguel_cidade ac
    ON ac.cidade = r.cidade AND ac.tipo_imovel = r.tipo_imovel
),

metricas AS (
  SELECT
    *,
    ROUND((mediana_preco_m2_regiao - preco_m2) / mediana_preco_m2_regiao * 100, 1) AS percentual_abaixo_mediana,
    qtd_anuncios_similares > 1 AS possivel_duplicado,
    qtd_anuncios_similares > 1 AND preco_anunciado <= menor_preco_grupo AS menor_preco_entre_similares,
    IF(qtd_anuncios_similares > 1, preco_anunciado - menor_preco_grupo, NULL) AS diferenca_para_menor_preco,
    GREATEST(DATE_DIFF(CURRENT_DATE(), data_referencia, DAY), 0) AS dias_anunciado,
    IF(preco_anterior > preco_anunciado,
       ROUND((preco_anterior - preco_anunciado) / preco_anterior * 100, 1), 0) AS percentual_queda_preco,
    -- rentabilidade "crua" (aluguel/m² de referência × 12 ÷ preço/m²); validada em `pontuado`
    aluguel_m2_referencia * 12 / preco_m2 * 100 AS rentabilidade_crua,
    ROUND(aluguel_m2_referencia * 12 / mediana_preco_m2_regiao * 100, 2) AS rentabilidade_regiao_pct,
    -- termômetro do bairro (vw_liquidez_bairros): quão rápido os imóveis saem
    CASE
      WHEN termometro_bairro IN ('Quente', 'Morno', 'Frio') THEN termometro_bairro
      ELSE 'Sem amostra'
    END AS liquidez_bairro,
    CASE
      WHEN bairro IS NULL OR n_bairro < 5 THEN 'Sem amostra'
      WHEN mediana_bairro >= mediana_cidade * 1.2 THEN 'Alto padrão'
      WHEN mediana_bairro <= mediana_cidade * 0.85 THEN 'Popular'
      ELSE 'Intermediário'
    END AS perfil_bairro
  FROM comparado
),

pontuado AS (
  SELECT
    *,
    -- Só estima quando é plausível: preço/m² muito abaixo da região quase sempre
    -- é área de terreno informada como área do imóvel, e inflaria a conta.
    -- Faixa de rentabilidade bruta realista no Brasil e imóveis comparáveis aos
    -- alugados (chácaras de milhares de m² não têm aluguel por m² comparável).
    IF(rentabilidade_crua BETWEEN 2 AND 12 AND area_total_m2 <= 1000
       AND IFNULL(percentual_abaixo_mediana, 0) <= 60,
       ROUND(rentabilidade_crua, 2), NULL) AS rentabilidade_bruta_pct,
    IF(rentabilidade_crua BETWEEN 2 AND 12 AND area_total_m2 <= 1000
       AND IFNULL(percentual_abaixo_mediana, 0) <= 60,
       ROUND(area_total_m2 * aluguel_m2_referencia, 0), NULL) AS aluguel_estimado,
    -- sinal de que o vendedor aceita negociar
    CASE
      WHEN percentual_queda_preco >= 5 OR dias_anunciado >= 120 THEN 'Forte'
      WHEN percentual_queda_preco > 0 OR dias_anunciado >= 60 THEN 'Moderado'
      ELSE 'Fraco'
    END AS sinal_negociacao,
    ROUND(LEAST(GREATEST(IFNULL(percentual_abaixo_mediana, 0), 0), 40) / 40 * 45, 1) AS score_preco,
    ROUND(LEAST(percentual_queda_preco, 20) / 20 * 15, 1) AS score_queda,
    -- tempo desconhecido (estoque da estreia do portal): nota neutra
    IFNULL(ROUND(LEAST(dias_anunciado, 180) / 180 * 5, 1), 2) AS score_tempo,
    CASE liquidez_bairro WHEN 'Quente' THEN 10 WHEN 'Morno' THEN 6 WHEN 'Frio' THEN 2 ELSE 4 END AS score_liquidez,
    IF(criterio_comparacao = 'bairro', 8, 3)
      + IF(IFNULL(qtd_imagens, 0) >= 5, 4, 0)
      + IF(quartos IS NOT NULL OR tipo_imovel = 'terreno', 3, 0) AS score_dados,
    CASE
      WHEN NOT possivel_duplicado THEN 7
      WHEN menor_preco_entre_similares THEN 10
      ELSE 0
    END AS score_duplicidade
  FROM metricas
),

final AS (
  SELECT
    *,
    ROUND(score_preco + score_queda + score_tempo + score_liquidez + score_dados + score_duplicidade, 1)
      AS score_final_radar
  FROM pontuado
)

SELECT
  id_imovel,
  titulo,
  descricao,
  tipo_imovel,
  finalidade,
  preco_anunciado,
  aluguel_estimado,
  rentabilidade_bruta_pct,
  rentabilidade_regiao_pct,
  criterio_aluguel,
  preco_anterior,
  condominio,
  iptu,
  area_total_m2,
  quartos,
  banheiros,
  vagas_garagem,
  bairro,
  cidade,
  estado,
  endereco_texto,
  latitude,
  longitude,
  anunciante,
  fonte,
  url_anuncio,
  qtd_anuncios_agrupados,
  portais,
  urls_anuncios,
  imagem_principal_url,
  imagens_urls,
  qtd_imagens,
  data_coleta,
  data_publicacao,
  data_primeira_captura,
  ROUND(preco_m2, 2) AS preco_m2,
  ROUND(mediana_preco_m2_regiao, 2) AS mediana_preco_m2_regiao,
  qtd_imoveis_regiao,
  criterio_comparacao,
  percentual_abaixo_mediana,
  chave_similaridade,
  qtd_anuncios_similares,
  menor_preco_grupo,
  diferenca_para_menor_preco,
  possivel_duplicado,
  menor_preco_entre_similares,
  dias_anunciado,
  percentual_queda_preco,
  sinal_negociacao,
  liquidez_bairro,
  indice_aquecimento_bairro,
  idade_estoque_bairro,
  tempo_ate_sair_bairro,
  metodo_liquidez,
  perfil_bairro,
  CAST(NULL AS STRING) AS nivel_valorizacao,  -- requer série histórica de preços por bairro
  score_preco,
  score_queda,
  score_tempo,
  score_liquidez,
  score_dados,
  score_duplicidade,
  score_final_radar,
  CASE
    WHEN IFNULL(percentual_abaixo_mediana, 0) <= 0 THEN 'Sem oportunidade'
    WHEN score_final_radar >= 65 THEN 'Oportunidade forte'
    WHEN score_final_radar >= 45 THEN 'Oportunidade média'
    ELSE 'Oportunidade fraca'
  END AS classificacao_final_radar,
  ARRAY_TO_STRING([
    IF(percentual_abaixo_mediana > 0,
       CONCAT(CAST(percentual_abaixo_mediana AS STRING), '% abaixo da mediana do ',
              IF(criterio_comparacao = 'bairro', 'bairro', 'município')), NULL),
    IF(percentual_queda_preco > 0,
       CONCAT('preço caiu ', CAST(percentual_queda_preco AS STRING), '%'), NULL),
    IF(dias_anunciado >= 90, CONCAT(CAST(dias_anunciado AS STRING), ' dias anunciado'), NULL),
    IF(menor_preco_entre_similares,
       CONCAT('menor preço entre ', CAST(qtd_anuncios_similares AS STRING), ' similares'), NULL),
    IF(possivel_duplicado AND NOT menor_preco_entre_similares, 'há similar mais barato', NULL),
    IF(liquidez_bairro = 'Quente', 'bairro aquecido (imóveis saem rápido)', NULL),
    IF(liquidez_bairro = 'Frio', 'bairro frio (estoque parado há mais tempo)', NULL)
  ], ' · ') AS motivo_final_radar
FROM final;
