-- ─────────────────────────────────────────────────────────────────────────────
-- Materialização da view de oportunidades.
-- A view vw_oportunidades_web recalcula tudo a cada consulta; esta tabela
-- congela o resultado e deixa as consultas do app quase instantâneas.
--
-- COMO AGENDAR (uma vez):
--   1. Console BigQuery → cole este SQL → botão "Schedule" (Consulta programada)
--   2. Frequência sugerida: a cada 6 horas (ou logo após o pipeline de coleta)
--   3. Local: mesmo do dataset real_estate
--
-- Depois aponte o backend para a tabela materializada:
--   RADAR_VIEW_OPORTUNIDADES=tb_oportunidades_web
-- ─────────────────────────────────────────────────────────────────────────────

CREATE OR REPLACE TABLE `radar-imobiliario.real_estate.tb_oportunidades_web`
CLUSTER BY cidade, bairro
AS
SELECT *
FROM `radar-imobiliario.real_estate.vw_oportunidades_web`;
