"""Configuração central via variáveis de ambiente (prefixo RADAR_)."""
from functools import lru_cache
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="RADAR_", env_file=".env", extra="ignore")

    # "bigquery" (produção) ou "local" (DuckDB sobre os CSVs do pipeline)
    fonte_dados: str = "bigquery"
    dados_locais_glob: str = str(
        Path(__file__).resolve().parents[2] / "pipelines" / "coletores" / "output" / "*_historico.csv"
    )

    project_id: str = "radar-imobiliario"
    dataset: str = "real_estate"
    view_oportunidades: str = "vw_oportunidades_web"
    mart_bairros: str = "mart_bairros_inteligencia"
    view_liquidez: str = "vw_liquidez_bairros"

    # Os Gemini 3.x só respondem no endpoint "global" do Vertex AI
    # (o 2.5 e o 2.0 foram desligados e davam 404 em us-central1).
    vertex_location: str = "global"
    vertex_model: str = "gemini-3.5-flash"
    vertex_fallback_models: str = "gemini-3.1-flash-lite,gemini-3-flash-preview"

    cors_origins: str = "http://localhost:3000"
    preco_minimo_venda: int = 30000
    cache_ttl_seconds: int = 3600
    max_page_size: int = 60
    warmup_habilitado: bool = True
    # Login obrigatório nos endpoints de dados (False só para dev/testes)
    auth_obrigatorio: bool = True

    # Pagamentos (Asaas). Sem chave, o checkout responde "ainda não configurado".
    asaas_url: str = "https://api-sandbox.asaas.com/v3"
    asaas_api_key: str = ""
    asaas_webhook_token: str = ""  # cabeçalho asaas-access-token dos webhooks
    # dias para pagar uma cobrança avulsa (Pix/boleto/cartão na página do Asaas)
    asaas_dias_vencimento: int = 3

    # API de Conversões da Meta. Sem token, nada é enviado. O token vem do Secret Manager.
    meta_pixel_id: str = "1642581727892901"
    meta_capi_token: str = ""
    meta_api_versao: str = "v23.0"
    meta_capi_test_code: str = ""  # código de teste do Gerenciador de Eventos (só para validar)

    @field_validator("asaas_url", "asaas_api_key", "asaas_webhook_token", "meta_capi_token", "meta_capi_test_code")
    @classmethod
    def _sem_espacos(cls, v: str) -> str:
        # segredo colado no console costuma vir com quebra de linha no fim
        return v.strip()

    @property
    def modo_local(self) -> bool:
        return self.fonte_dados.lower() == "local"

    @property
    def tabela_oportunidades(self) -> str:
        if self.modo_local:
            return "`tb_oportunidades_web`"
        return f"`{self.project_id}.{self.dataset}.{self.view_oportunidades}`"

    @property
    def tabela_liquidez(self) -> str:
        if self.modo_local:
            return f"`{self.view_liquidez}`"
        return f"`{self.project_id}.{self.dataset}.{self.view_liquidez}`"

    @property
    def tabela_bairros(self) -> str:
        return f"`{self.project_id}.{self.dataset}.{self.mart_bairros}`"

    @property
    def modelos_vertex(self) -> list[str]:
        modelos = [self.vertex_model] + [
            m.strip() for m in self.vertex_fallback_models.split(",") if m.strip()
        ]
        # remove duplicados preservando ordem
        return list(dict.fromkeys(modelos))


@lru_cache
def get_settings() -> Settings:
    return Settings()
