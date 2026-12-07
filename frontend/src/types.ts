export type Modulo = "venda" | "aluguel";

export interface Filtros {
  modulo: Modulo;
  cidades: string[];
  bairros: string[];
  tipos: string[];
  classificacoes: string[];
  scoreMin: number;
  descontoMin: number;
}

export const FILTROS_VAZIOS: Filtros = {
  modulo: "venda",
  cidades: [],
  bairros: [],
  tipos: [],
  classificacoes: [],
  scoreMin: 0,
  descontoMin: 0,
};

export interface Imovel {
  id_imovel: string;
  titulo: string | null;
  cidade: string | null;
  bairro: string | null;
  tipo_imovel: string | null;
  preco: number | null;
  preco_m2: number | null;
  mediana_preco_m2_regiao: number | null;
  area_total_m2: number | null;
  quartos: number | null;
  banheiros: number | null;
  vagas_garagem: number | null;
  percentual_abaixo_mediana: number | null;
  score: number | null;
  classificacao: string | null;
  motivo: string | null;
  imagem_url: string | null;
  url_anuncio: string | null;
  latitude: number | null;
  longitude: number | null;
  possivel_duplicado: boolean | null;
  menor_preco_entre_similares: boolean | null;
  qtd_anuncios_similares: number | null;
  diferenca_para_menor_preco: number | null;
  liquidez_bairro: string | null;
  perfil_bairro: string | null;
  nivel_valorizacao: string | null;
  dias_anunciado: number | null;
  percentual_queda_preco: number | null;
  sinal_negociacao: string | null;
  preco_anterior: number | null;
  data_publicacao: string | null;
  finalidade: string | null;
  aluguel_estimado: number | null;
  rentabilidade_bruta_pct: number | null;
  criterio_aluguel: string | null;
}

export interface ComposicaoScore {
  preco: number | null;
  queda: number | null;
  tempo: number | null;
  liquidez: number | null;
  dados: number | null;
  duplicidade: number | null;
}

export interface ImovelDetalhe extends Imovel {
  descricao: string | null;
  endereco_texto: string | null;
  anunciante: string | null;
  imagens: string[];
  criterio_comparacao: string | null;
  qtd_imoveis_regiao: number | null;
  condominio: number | null;
  iptu: number | null;
  composicao_score: ComposicaoScore;
  indice_aquecimento_bairro: number | null;
  idade_estoque_bairro: number | null;
  tempo_ate_sair_bairro: number | null;
  metodo_liquidez: string | null;
  comparaveis: Imovel[];
}

export interface PaginaImoveis {
  items: Imovel[];
  total: number;
  page: number;
  pages: number;
  page_size: number;
}

export interface Kpis {
  total_imoveis: number;
  cidades: number;
  bairros: number;
  desconto_medio: number | null;
  maior_score: number | null;
  possiveis_duplicados: number;
  oportunidades_fortes: number;
  preco_m2_medio: number | null;
  preco_mediano: number | null;
  rentabilidade_media: number | null;
}

export interface CidadeAgg {
  cidade: string;
  qtd: number;
  score_medio: number | null;
}

export interface Stats {
  kpis: Kpis;
  por_cidade: CidadeAgg[];
}

export interface BairroAgg {
  cidade: string;
  bairro: string;
  qtd_imoveis: number;
  score_medio: number | null;
  desconto_medio: number | null;
  preco_m2_medio: number | null;
  preco_medio: number | null;
  possiveis_duplicados: number;
}

export type Termometro = "Quente" | "Morno" | "Frio" | "Amostra pequena";

export interface LiquidezBairro {
  nivel: "bairro" | "cidade";
  cidade: string;
  tipo_imovel: string;
  bairro: string | null;
  estoque_ativo: number;
  idade_mediana_estoque: number | null;
  idade_mediana_cidade: number | null;
  saidas_90d: number;
  tempo_mediano_ate_sair: number | null;
  meses_de_estoque: number | null;
  coletas_90d: number;
  metodo: "giro" | "idade do estoque" | null;
  indice_aquecimento: number | null;
  termometro: Termometro | null;
}

export interface Facets {
  cidades: string[];
  bairros: string[];
  tipos: string[];
  classificacoes: string[];
}

export interface PontoMapa {
  id_imovel: string;
  titulo: string | null;
  cidade: string | null;
  bairro: string | null;
  preco: number | null;
  score: number | null;
  classificacao: string | null;
  percentual_abaixo_mediana: number | null;
  url_anuncio: string | null;
  latitude: number;
  longitude: number;
}

export interface RespostaIA {
  resposta: string;
  modelo: string | null;
}

export type Ordenacao = "score" | "desconto" | "preco_asc" | "preco_desc" | "rentabilidade";
