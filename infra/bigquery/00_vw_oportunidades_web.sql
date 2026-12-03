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
--   2. 01_materializar_oportunidades.sql (congela em tb_oportunidades_web)
--
-- ── Regras ───────────────────────────────────────────────────────────────────
-- Região de comparação: cidade + tipo + bairro quando o bairro tem ≥ 5
--   anúncios; senão cidade + tipo. Mediana (não média) para resistir a outliers.
-- Duplicados: mesma cidade, tipo, bairro, área (m² inteiro), quartos, banheiros
--   e vagas — o mesmo imóvel anunciado por mais de um corretor.
-- Faixas plausíveis de área e preço/m² descartam dados corrompidos.
-- Score (0–100):
--   preço        até 45  desconto vs. mediana, saturando em 40%
--   queda        até 15  queda de preço anunciada, saturando em 20%
--   tempo        até  5  dias anunciado, saturando em 180
--   liquidez     até 10  Alta 10 · Média 6 · Baixa 2 (qtd. anúncios no bairro)
--   dados        até 15  comparação por bairro (8) + ≥5 fotos (4) + quartos (3)
--   duplicidade  até 10  menor preço entre similares 10 · único 7 · mais caro 0
-- Classificação: desconto ≤ 0 → "Sem oportunidade"; senão score ≥ 65 forte,
--   ≥ 45 média, abaixo disso fraca.
-- ─────────────────────────────────────────────────────────────────────────────

CREATE OR REPLACE VIEW `radar-imobiliario.real_estate.vw_oportunidades_web` AS
WITH base AS (
  SELECT
    id_imovel,
    titulo,
    -- coletas antigas gravaram o menu/banner da OLX como descrição; o menu
    -- contém "Aluguel" e derrubava o anúncio no filtro de aluguel do app
    IF(REGEXP_CONTAINS(LOWER(descricao), r'ir para o menu principal|ir para o conte|cons[oó]rcio f[aá]cil'),
       NULL, descricao) AS descricao,
    LOWER(TRIM(tipo_imovel)) AS tipo_imovel,
    finalidade,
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
    COALESCE(data_publicacao, data_primeira_captura, data_coleta) AS data_referencia
  FROM `radar-imobiliario.real_estate.raw_olx_historico`
  WHERE ativo = TRUE
    AND preco_anunciado > 0
    AND area_total_m2 > 0
    -- Faixas plausíveis (mesmas de pipelines/radar_pipeline/comum/validacao.py).
    -- Protegem contra dados legados com área lida errado ("1.200 m²" → 1,2).
    AND (
      (LOWER(TRIM(tipo_imovel)) = 'terreno'
        AND area_total_m2 BETWEEN 40 AND 5000000
        AND preco_anunciado / area_total_m2 BETWEEN 2 AND 30000)
      OR (LOWER(TRIM(tipo_imovel)) != 'terreno'
        AND area_total_m2 BETWEEN 20 AND 10000
        AND preco_anunciado / area_total_m2 BETWEEN 150 AND 60000)
    )
  QUALIFY ROW_NUMBER() OVER (PARTITION BY id_imovel ORDER BY data_ultima_captura DESC) = 1
),

regiao AS (
  SELECT
    *,
    COUNT(*) OVER (PARTITION BY cidade, tipo_imovel, bairro) AS n_bairro,
    PERCENTILE_CONT(preco_m2, 0.5) OVER (PARTITION BY cidade, tipo_imovel, bairro) AS mediana_bairro,
    COUNT(*) OVER (PARTITION BY cidade, tipo_imovel) AS n_cidade,
    PERCENTILE_CONT(preco_m2, 0.5) OVER (PARTITION BY cidade, tipo_imovel) AS mediana_cidade,
    CONCAT(
      cidade, '|', tipo_imovel, '|', IFNULL(LOWER(bairro), ''), '|',
      CAST(CAST(ROUND(area_total_m2) AS INT64) AS STRING), '|',
      IFNULL(CAST(quartos AS STRING), ''), '|',
      IFNULL(CAST(banheiros AS STRING), ''), '|',
      IFNULL(CAST(vagas_garagem AS STRING), '')
    ) AS chave_similaridade
  FROM base
),

comparado AS (
  SELECT
    *,
    IF(bairro IS NOT NULL AND n_bairro >= 5, mediana_bairro, mediana_cidade) AS mediana_preco_m2_regiao,
    IF(bairro IS NOT NULL AND n_bairro >= 5, 'bairro', 'cidade') AS criterio_comparacao,
    IF(bairro IS NOT NULL AND n_bairro >= 5, n_bairro, n_cidade) AS qtd_imoveis_regiao,
    COUNT(*) OVER (PARTITION BY chave_similaridade) AS qtd_anuncios_similares,
    MIN(preco_anunciado) OVER (PARTITION BY chave_similaridade) AS menor_preco_grupo
  FROM regiao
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
    CASE
      WHEN bairro IS NULL THEN 'Não informada'
      WHEN n_bairro >= 30 THEN 'Alta'
      WHEN n_bairro >= 10 THEN 'Média'
      ELSE 'Baixa'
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
    -- sinal de que o vendedor aceita negociar
    CASE
      WHEN percentual_queda_preco >= 5 OR dias_anunciado >= 120 THEN 'Forte'
      WHEN percentual_queda_preco > 0 OR dias_anunciado >= 60 THEN 'Moderado'
      ELSE 'Fraco'
    END AS sinal_negociacao,
    ROUND(LEAST(GREATEST(IFNULL(percentual_abaixo_mediana, 0), 0), 40) / 40 * 45, 1) AS score_preco,
    ROUND(LEAST(percentual_queda_preco, 20) / 20 * 15, 1) AS score_queda,
    ROUND(LEAST(dias_anunciado, 180) / 180 * 5, 1) AS score_tempo,
    CASE liquidez_bairro WHEN 'Alta' THEN 10 WHEN 'Média' THEN 6 ELSE 2 END AS score_liquidez,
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
    IF(liquidez_bairro = 'Alta', 'bairro com alta liquidez', NULL)
  ], ' · ') AS motivo_final_radar
FROM final;
