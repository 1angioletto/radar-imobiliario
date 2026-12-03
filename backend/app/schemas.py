"""Modelos Pydantic (contrato da API)."""
from typing import Optional

from pydantic import BaseModel, Field


class Filtros(BaseModel):
    """Filtros aceitos em todos os endpoints de leitura."""

    cidades: list[str] = Field(default_factory=list)
    bairros: list[str] = Field(default_factory=list)
    tipos: list[str] = Field(default_factory=list)
    classificacoes: list[str] = Field(default_factory=list)
    score_min: float = 0
    desconto_min: float = 0
    busca: Optional[str] = None


class Imovel(BaseModel):
    id_imovel: str
    titulo: Optional[str] = None
    cidade: Optional[str] = None
    bairro: Optional[str] = None
    tipo_imovel: Optional[str] = None
    preco: Optional[float] = None
    preco_m2: Optional[float] = None
    mediana_preco_m2_regiao: Optional[float] = None
    area_total_m2: Optional[float] = None
    quartos: Optional[int] = None
    banheiros: Optional[int] = None
    vagas_garagem: Optional[int] = None
    percentual_abaixo_mediana: Optional[float] = None
    score: Optional[float] = None
    classificacao: Optional[str] = None
    motivo: Optional[str] = None
    imagem_url: Optional[str] = None
    url_anuncio: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    possivel_duplicado: Optional[bool] = None
    menor_preco_entre_similares: Optional[bool] = None
    qtd_anuncios_similares: Optional[int] = None
    diferenca_para_menor_preco: Optional[float] = None
    liquidez_bairro: Optional[str] = None
    perfil_bairro: Optional[str] = None
    nivel_valorizacao: Optional[str] = None
    dias_anunciado: Optional[int] = None
    percentual_queda_preco: Optional[float] = None
    sinal_negociacao: Optional[str] = None
    preco_anterior: Optional[float] = None
    data_publicacao: Optional[str] = None


class ComposicaoScore(BaseModel):
    preco: Optional[float] = None
    queda: Optional[float] = None
    tempo: Optional[float] = None
    liquidez: Optional[float] = None
    dados: Optional[float] = None
    duplicidade: Optional[float] = None


class ImovelDetalhe(Imovel):
    descricao: Optional[str] = None
    endereco_texto: Optional[str] = None
    anunciante: Optional[str] = None
    imagens: list[str] = Field(default_factory=list)
    criterio_comparacao: Optional[str] = None
    qtd_imoveis_regiao: Optional[int] = None
    condominio: Optional[float] = None
    iptu: Optional[float] = None
    composicao_score: ComposicaoScore = Field(default_factory=ComposicaoScore)
    comparaveis: list[Imovel] = Field(default_factory=list)


class PaginaImoveis(BaseModel):
    items: list[Imovel]
    total: int
    page: int
    pages: int
    page_size: int


class Kpis(BaseModel):
    total_imoveis: int
    cidades: int
    bairros: int
    desconto_medio: Optional[float] = None
    maior_score: Optional[float] = None
    possiveis_duplicados: int
    oportunidades_fortes: int = 0
    preco_m2_medio: Optional[float] = None


class CidadeAgg(BaseModel):
    cidade: str
    qtd: int
    score_medio: Optional[float] = None


class Stats(BaseModel):
    kpis: Kpis
    por_cidade: list[CidadeAgg]


class BairroAgg(BaseModel):
    cidade: str
    bairro: str
    qtd_imoveis: int
    score_medio: Optional[float] = None
    desconto_medio: Optional[float] = None
    preco_m2_medio: Optional[float] = None
    preco_medio: Optional[float] = None
    possiveis_duplicados: int = 0


class Facets(BaseModel):
    cidades: list[str]
    bairros: list[str]
    tipos: list[str]
    classificacoes: list[str]


class PontoMapa(BaseModel):
    id_imovel: str
    titulo: Optional[str] = None
    cidade: Optional[str] = None
    bairro: Optional[str] = None
    preco: Optional[float] = None
    score: Optional[float] = None
    classificacao: Optional[str] = None
    percentual_abaixo_mediana: Optional[float] = None
    url_anuncio: Optional[str] = None
    latitude: float
    longitude: float


class PerguntaIA(BaseModel):
    pergunta: str
    filtros: Filtros = Field(default_factory=Filtros)


class RespostaIA(BaseModel):
    resposta: str
    modelo: Optional[str] = None
