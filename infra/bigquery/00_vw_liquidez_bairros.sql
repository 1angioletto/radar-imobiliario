-- ─────────────────────────────────────────────────────────────────────────────
-- vw_liquidez_bairros — termômetro de mercado por bairro (e por cidade)
--
-- Responde: "os imóveis desta região saem rápido ou ficam parados?"
-- Uma linha por finalidade (venda/aluguel) × cidade × tipo × bairro, mais uma
-- linha por cidade (nivel = 'cidade', bairro NULL) como referência.
--
-- Executar ANTES de 01_vw_oportunidades_web.sql (que usa esta view no score).
-- Também roda em DuckDB no modo local do backend (traduzido com sqlglot).
--
-- ── Métricas ─────────────────────────────────────────────────────────────────
-- Anúncios do mesmo imóvel (OLX + VivaReal, corretores diferentes) contam UMA
-- vez — mesma regra de agrupamento da vw_oportunidades_web (bairro, área,
-- quartos, banheiros, vagas e preço exato); a idade é a do anúncio mais antigo.
--
-- estoque_ativo              imóveis no ar na última coleta
-- idade_mediana_estoque      há quantos dias, na mediana, os ativos estão no ar
-- saidas_90d                 anúncios que saíram do ar (vendido/alugado ou
--                            retirado) detectados nos últimos 90 dias, vistos
--                            até 7 dias antes de sumir.
--                            Re-anúncio NÃO conta: se há um ativo com a mesma
--                            chave (bairro, área, quartos, banheiros, vagas),
--                            o imóvel só trocou de anúncio.
-- tempo_mediano_ate_sair     dias entre publicação e a última vez visto
-- meses_de_estoque           estoque ÷ saídas por mês (padrão do mercado:
--                            < 3 quente · 3–6 equilibrado · > 6 frio)
--
-- ── Índice de aquecimento (0–100) e método ───────────────────────────────────
-- 'giro'  (precisa de ≥ 6 coletas nos últimos 90 dias, ≥ 5 saídas e a cidade
--         não bater no teto de ~2.500 anúncios da coleta OLX):
--         60% meses de estoque (≤ 2 → 100, ≥ 12 → 0)
--         40% tempo até sair   (≤ 30 dias → 100, ≥ 180 → 0)
-- 'idade do estoque' (fallback, funciona com 1 coleta):
--         idade mediana do bairro ÷ idade mediana da cidade
--         (metade da cidade → 100, igual → 50, 1,5× → 0)
-- Termômetro: ≥ 65 Quente · ≥ 40 Morno · < 40 Frio · < 5 anúncios: Amostra pequena
-- ─────────────────────────────────────────────────────────────────────────────

CREATE OR REPLACE VIEW `radar-imobiliario.real_estate.vw_liquidez_bairros` AS
-- Estreia de cada portal em cada mercado (fonte × finalidade × cidade × tipo):
-- anúncio sem data de publicação visto até 7 dias depois da estreia tem idade
-- DESCONHECIDA (o VivaReal não informa a data na listagem; sem isso o estoque
-- inicial pareceria recém-publicado). Os 7 dias cobrem estreias parciais
-- (cidade bloqueada no 1º dia e completada depois).
WITH estreias AS (
  SELECT fonte, finalidade, cidade, tipo_imovel, MIN(data_primeira_captura) AS estreia_fonte
  FROM `radar-imobiliario.real_estate.raw_olx_historico`
  GROUP BY fonte, finalidade, cidade, tipo_imovel
),

base AS (
  SELECT
    id_imovel,
    IF(LOWER(TRIM(finalidade)) = 'aluguel', 'aluguel', 'venda') AS finalidade,
    TRIM(cidade) AS cidade,
    LOWER(TRIM(tipo_imovel)) AS tipo_imovel,
    IF(REGEXP_CONTAINS(LOWER(bairro), r'(à|a) venda|para venda|dormit|quartos?\b|^casa |^terreno'),
       NULL, NULLIF(TRIM(bairro), '')) AS bairro,
    IFNULL(ativo, TRUE) AS ativo,
    IF(data_publicacao IS NULL AND data_primeira_captura <= DATE_ADD(estreia_fonte, INTERVAL 7 DAY), NULL,
       COALESCE(data_publicacao, data_primeira_captura, data_coleta)) AS data_entrada,
    fonte,
    preco_anunciado,
    area_total_m2,
    quartos,
    banheiros,
    vagas_garagem,
    data_publicacao,
    data_primeira_captura,
    data_ultima_captura,
    -- detecção da saída: quando a coleta percebeu que o anúncio sumiu
    CAST(IFNULL(data_ultima_execucao, CAST(data_ultima_captura AS DATETIME)) AS DATE) AS data_deteccao,
    CONCAT(
      IFNULL(LOWER(TRIM(bairro)), ''), '|',
      CAST(CAST(ROUND(IFNULL(area_total_m2, 0)) AS INT64) AS STRING), '|',
      IFNULL(CAST(quartos AS STRING), ''), '|',
      IFNULL(CAST(banheiros AS STRING), ''), '|',
      IFNULL(CAST(vagas_garagem AS STRING), '')
    ) AS chave
  FROM `radar-imobiliario.real_estate.raw_olx_historico`
  LEFT JOIN estreias USING (fonte, finalidade, cidade, tipo_imovel)
  WHERE preco_anunciado > 0 AND cidade IS NOT NULL
  QUALIFY ROW_NUMBER() OVER (PARTITION BY id_imovel ORDER BY data_ultima_captura DESC) = 1
),

-- Mesmo imóvel em vários anúncios conta uma vez (ativos e saídas separados);
-- fica a data de entrada mais antiga do grupo.
agrupados AS (
  SELECT
    *,
    MIN(data_entrada) OVER (PARTITION BY grupo_anuncio, ativo) AS data_entrada_grupo
  FROM (
    SELECT
      *,
      IF(bairro IS NULL OR IFNULL(area_total_m2, 0) <= 0, id_imovel, CONCAT(
        finalidade, '|', cidade, '|', tipo_imovel, '|', LOWER(bairro), '|',
        CAST(CAST(ROUND(area_total_m2) AS INT64) AS STRING), '|',
        IFNULL(CAST(quartos AS STRING), ''), '|',
        IFNULL(CAST(banheiros AS STRING), ''), '|',
        IFNULL(CAST(vagas_garagem AS STRING), ''), '|',
        CAST(CAST(ROUND(preco_anunciado) AS INT64) AS STRING)
      )) AS grupo_anuncio
    FROM base
  ) b
),

imoveis AS (
  SELECT * FROM agrupados
  QUALIFY ROW_NUMBER() OVER (
    PARTITION BY grupo_anuncio, ativo
    ORDER BY IF(data_publicacao IS NULL, 1, 0), data_ultima_captura DESC, id_imovel
  ) = 1
),

-- "hoje" de cada mercado = data da última coleta (não a data do relógio):
-- se a coleta atrasar, as janelas não ficam vazias.
mercado AS (
  SELECT
    finalidade, cidade, tipo_imovel,
    MAX(data_ultima_captura) AS data_ref,
    COUNT(DISTINCT data_ultima_captura) AS coletas_total
  FROM base
  GROUP BY finalidade, cidade, tipo_imovel
),

-- Dias com coleta por mercado: cada carga fica registrada em raw_olx_stage
-- (append). Une com as datas do histórico para funcionar também sem a stage.
datas_coleta AS (
  SELECT
    IF(LOWER(TRIM(finalidade)) = 'aluguel', 'aluguel', 'venda') AS finalidade,
    TRIM(cidade) AS cidade,
    LOWER(TRIM(tipo_imovel)) AS tipo_imovel,
    data_coleta AS data
  FROM `radar-imobiliario.real_estate.raw_olx_stage`
  WHERE data_coleta IS NOT NULL
  UNION DISTINCT
  SELECT finalidade, cidade, tipo_imovel, data_ultima_captura FROM base
),

coletas_recentes AS (
  SELECT d.finalidade, d.cidade, d.tipo_imovel, COUNT(DISTINCT d.data) AS coletas_90d
  FROM datas_coleta d
  JOIN mercado m USING (finalidade, cidade, tipo_imovel)
  WHERE d.data >= DATE_SUB(m.data_ref, INTERVAL 90 DAY) AND d.data <= m.data_ref
  GROUP BY d.finalidade, d.cidade, d.tipo_imovel
),

-- Teto da coleta OLX (50 páginas × 50 ≈ 2.500 anúncios por busca). O VivaReal
-- é dividido por faixa de preço e não tem esse teto.
estoque_olx AS (
  SELECT finalidade, cidade, tipo_imovel, COUNTIF(ativo) AS estoque_olx
  FROM base WHERE fonte = 'olx_playwright'
  GROUP BY finalidade, cidade, tipo_imovel
),

chaves_ativas AS (
  SELECT DISTINCT finalidade, cidade, tipo_imovel, chave FROM base WHERE ativo
),

eventos AS (
  SELECT
    b.*,
    m.data_ref,
    -- Saída só conta se o anúncio foi visto até 7 dias antes de sumir: sem
    -- coleta frequente não se sabe quando saiu (ex.: lacunas de junho/julho,
    -- dados velhos desativados agora). Re-anúncio (mesma chave ativa) não conta.
    NOT b.ativo AND ca.chave IS NULL
      AND DATE_DIFF(b.data_deteccao, b.data_ultima_captura, DAY) <= 7 AS saiu,
    DATE_DIFF(m.data_ref, b.data_entrada_grupo, DAY) AS idade_dias,
    -- sem data de publicação e visto uma única vez, o tempo até sair é
    -- desconhecido (não zero)
    IF(b.data_publicacao IS NULL AND b.data_primeira_captura = b.data_ultima_captura,
       NULL, DATE_DIFF(b.data_ultima_captura, b.data_entrada_grupo, DAY)) AS dias_ate_sair,
    b.data_deteccao >= DATE_SUB(m.data_ref, INTERVAL 90 DAY) AS na_janela
  FROM imoveis b
  JOIN mercado m USING (finalidade, cidade, tipo_imovel)
  LEFT JOIN chaves_ativas ca
    ON ca.finalidade = b.finalidade AND ca.cidade = b.cidade
   AND ca.tipo_imovel = b.tipo_imovel AND ca.chave = b.chave
),

-- agregação por bairro e por cidade (bairro NULL = cidade inteira)
agregado AS (
  SELECT
    'bairro' AS nivel, finalidade, cidade, tipo_imovel, bairro,
    COUNTIF(ativo) AS estoque_ativo,
    APPROX_QUANTILES(IF(ativo, idade_dias, NULL), 2)[OFFSET(1)] AS idade_mediana_estoque,
    COUNTIF(saiu AND na_janela) AS saidas_90d,
    APPROX_QUANTILES(IF(saiu AND na_janela, dias_ate_sair, NULL), 2)[OFFSET(1)] AS tempo_mediano_ate_sair
  FROM eventos
  WHERE bairro IS NOT NULL
  GROUP BY finalidade, cidade, tipo_imovel, bairro
  UNION ALL
  SELECT
    'cidade' AS nivel, finalidade, cidade, tipo_imovel, CAST(NULL AS STRING) AS bairro,
    COUNTIF(ativo),
    APPROX_QUANTILES(IF(ativo, idade_dias, NULL), 2)[OFFSET(1)],
    COUNTIF(saiu AND na_janela),
    APPROX_QUANTILES(IF(saiu AND na_janela, dias_ate_sair, NULL), 2)[OFFSET(1)]
  FROM eventos
  GROUP BY finalidade, cidade, tipo_imovel
),

com_cidade AS (
  SELECT
    a.*,
    c.idade_mediana_estoque AS idade_mediana_cidade,
    IFNULL(r.coletas_90d, 0) AS coletas_90d,
    m.data_ref,
    IF(a.saidas_90d > 0, ROUND(a.estoque_ativo / (a.saidas_90d / 3), 1), NULL) AS meses_de_estoque,
    -- mercado que bate no teto da coleta OLX: a "borda" da lista muda todo
    -- dia e as saídas não são confiáveis
    IFNULL(o.estoque_olx, 0) >= 2400 AS cidade_truncada,
    IFNULL(r.coletas_90d, 0) >= 6 AND a.saidas_90d >= 5 AND IFNULL(o.estoque_olx, 0) < 2400 AS usa_giro
  FROM agregado a
  JOIN mercado m USING (finalidade, cidade, tipo_imovel)
  LEFT JOIN coletas_recentes r USING (finalidade, cidade, tipo_imovel)
  LEFT JOIN estoque_olx o USING (finalidade, cidade, tipo_imovel)
  LEFT JOIN agregado c
    ON c.nivel = 'cidade' AND c.finalidade = a.finalidade
   AND c.cidade = a.cidade AND c.tipo_imovel = a.tipo_imovel
),

indice AS (
  SELECT
    *,
    CASE
      WHEN usa_giro THEN ROUND(100 * (
        0.6 * LEAST(GREATEST((12 - IFNULL(meses_de_estoque, 12)) / 10, 0), 1)
        + 0.4 * LEAST(GREATEST((180 - IFNULL(tempo_mediano_ate_sair, 180)) / 150, 0), 1)
      ))
      WHEN idade_mediana_cidade > 0 AND idade_mediana_estoque IS NOT NULL THEN ROUND(100 *
        LEAST(GREATEST(1.5 - idade_mediana_estoque / idade_mediana_cidade, 0), 1))
    END AS indice_aquecimento
  FROM com_cidade
)

SELECT
  nivel,
  finalidade,
  cidade,
  tipo_imovel,
  bairro,
  estoque_ativo,
  idade_mediana_estoque,
  idade_mediana_cidade,
  saidas_90d,
  tempo_mediano_ate_sair,
  meses_de_estoque,
  coletas_90d,
  cidade_truncada,
  data_ref,
  IF(usa_giro, 'giro', 'idade do estoque') AS metodo,
  indice_aquecimento,
  CASE
    WHEN estoque_ativo + saidas_90d < 5 OR indice_aquecimento IS NULL THEN 'Amostra pequena'
    WHEN indice_aquecimento >= 65 THEN 'Quente'
    WHEN indice_aquecimento >= 40 THEN 'Morno'
    ELSE 'Frio'
  END AS termometro
FROM indice;
