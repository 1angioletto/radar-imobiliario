import type {
  BairroAgg, Facets, Filtros, ImovelDetalhe, LiquidezBairro, Ordenacao, PaginaImoveis, PontoMapa, RespostaIA, Stats,
} from "@/types";

import { auth } from "@/lib/firebase";
import type { Origem } from "@/lib/origem";
import { dadosRastreio } from "@/lib/rastreio";
import type { Segmento } from "@/lib/segmentos";

const API = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export interface Conta {
  email: string | null;
  plano: string;
  modulos: string[];
  cidades: string[];
  validade: string | null;
  vencida: boolean;
  papel: "cliente" | "admin";
  segmento: Segmento | null;
  assinatura: { status: "aguardando" | "ativa" | "cancelada"; plano?: string; ultimo_pagamento?: string | null } | null;
  usuarios: number;
  membro_de_equipe: boolean;
}

export type Situacao = "teste" | "ativo" | "vencendo" | "vencido" | "desativado";

export interface UsuarioAdmin {
  uid: string;
  email: string | null;
  plano: string | null;
  plano_id: string | null;
  modulos: string[];
  cidades: string[];
  validade: string | null;
  ativo: boolean;
  papel: "cliente" | "admin";
  segmento: Segmento | null;
  origem: Origem | null;
  usuarios: number;
  titular: string | null;
  titular_email: string | null;
  criado_em: string | null;
  ultimo_acesso: string | null;
  situacao: Situacao;
}

export interface PlanoCatalogo {
  id: string;
  nome: string;
  modulos: string[];
  max_cidades: number;
  dias: number;
  preco_centavos: number;
  descricao: string;
  ativo: boolean;
  ordem: number;
}

export interface Convite {
  email: string;
  plano: string;
  modulos: string[];
  cidades: string[];
  validade: string | null;
  criado_em?: string;
}

export interface ResumoAdmin {
  usuarios: number;
  por_situacao: Partial<Record<Situacao, number>>;
  por_segmento: Partial<Record<Segmento | "sem", number>>;
  convites: number;
}

/** Erro da API com o status HTTP (401 sem login, 402 plano vencido, 403 fora do plano). */
export class ErroApi extends Error {
  constructor(message: string, public status: number) {
    super(message);
  }
}

function qs(filtros: Filtros, extra: Record<string, string | number | undefined> = {}): string {
  const p = new URLSearchParams();
  p.set("modulo", filtros.modulo);
  filtros.cidades.forEach((v) => p.append("cidades", v));
  filtros.bairros.forEach((v) => p.append("bairros", v));
  filtros.tipos.forEach((v) => p.append("tipos", v));
  filtros.classificacoes.forEach((v) => p.append("classificacoes", v));
  if (filtros.scoreMin > 0) p.set("score_min", String(filtros.scoreMin));
  if (filtros.descontoMin > 0) p.set("desconto_min", String(filtros.descontoMin));
  Object.entries(extra).forEach(([k, v]) => {
    if (v !== "" && v != null) p.set(k, String(v));
  });
  return p.toString();
}

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  // token renovado automaticamente pelo Firebase quando perto de expirar
  const token = await auth.currentUser?.getIdToken();
  const headers = new Headers(init?.headers);
  if (token) headers.set("Authorization", `Bearer ${token}`);
  const res = await fetch(`${API}${path}`, { ...init, headers });
  if (!res.ok) {
    const body = await res.json().catch(() => null);
    throw new ErroApi(body?.detail ?? `Erro ${res.status} ao consultar a API`, res.status);
  }
  return res.json();
}

const json = (method: string, body: unknown): RequestInit => ({
  method,
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(body),
});

export const admin = {
  resumo: () => req<ResumoAdmin>("/api/admin/resumo"),
  usuarios: (busca = "", segmento = "") =>
    req<UsuarioAdmin[]>(`/api/admin/usuarios?busca=${encodeURIComponent(busca)}&segmento=${encodeURIComponent(segmento)}`),
  editarUsuario: (uid: string, dados: Record<string, unknown>) =>
    req<UsuarioAdmin>(`/api/admin/usuarios/${uid}`, json("PATCH", dados)),
  aplicarPlano: (uid: string, plano_id: string, cidades: string[], dias?: number) =>
    req<UsuarioAdmin>(`/api/admin/usuarios/${uid}/plano`, json("POST", { plano_id, cidades, dias })),
  convites: () => req<Convite[]>("/api/admin/convites"),
  convidar: (email: string, plano_id: string, cidades: string[], dias?: number) =>
    req<{ destino: "conta" | "convite" }>("/api/admin/convites", json("POST", { email, plano_id, cidades, dias })),
  removerConvite: (email: string) => req(`/api/admin/convites/${encodeURIComponent(email)}`, { method: "DELETE" }),
  planos: () => req<PlanoCatalogo[]>("/api/admin/planos"),
  salvarPlano: (p: PlanoCatalogo) => req<PlanoCatalogo>(`/api/admin/planos/${p.id}`, json("PUT", p)),
  cidades: () => req<string[]>("/api/admin/cidades"),
  precos: () => req<TabelaPrecos>("/api/admin/precos"),
  salvarPrecos: (t: TabelaPrecos) => req<TabelaPrecos>("/api/admin/precos", json("PUT", t)),
};

export type FormaPagamento = "mensal" | "avulso";

/** Tabela de preços (centavos): por módulo por cidade, desconto de pacote e usuários extras. */
export interface TabelaPrecos {
  modulos: Record<"aluguel" | "venda", number>;
  desconto_pacote_pct: number;
  usuarios_incluidos: number;
  preco_usuario_extra: number;
  max_cidades: number;
  max_usuarios: number;
  dias_avulso: number;
}

export interface MembroEquipe {
  uid: string | null;
  email: string;
  situacao: "ativo" | "convidado";
}

/** Preços (público, sem login), checkout no Asaas e equipe do titular. */
export const pagamentos = {
  precos: () => req<TabelaPrecos>("/api/precos"),
  cidades: () => req<string[]>("/api/precos/cidades"),
  checkout: (d: { modulos: string[]; cidades: string[]; usuarios: number; forma: FormaPagamento; nome: string; cpf_cnpj: string; aceite_termos: boolean }) =>
    req<{ pedido: string; url: string }>("/api/pagamentos/checkout", json("POST", d)),
  cancelarAssinatura: () => req("/api/pagamentos/assinatura/cancelar", { method: "POST" }),
};

export const equipe = {
  listar: () => req<{ usuarios: number; vagas: number; membros: MembroEquipe[] }>("/api/equipe"),
  convidar: (email: string) => req<MembroEquipe>("/api/equipe", json("POST", { email })),
  remover: (email: string) => req(`/api/equipe/${encodeURIComponent(email)}`, { method: "DELETE" }),
};

export const api = {
  conta: () => req<Conta>("/api/conta"),
  // fim do cadastro: leva a origem da campanha e, se aceitou cookies, os dados da API de Conversões
  definirSegmento: (segmento: Segmento, origem?: Origem) =>
    req<Conta>("/api/conta/segmento", json("POST", { segmento, ...(origem ? { origem } : {}), rastreio: dadosRastreio() })),
  imoveis: (filtros: Filtros, o: { page?: number; pageSize?: number; ordenar?: Ordenacao; busca?: string } = {}) =>
    req<PaginaImoveis>(
      `/api/imoveis?${qs(filtros, { page: o.page ?? 1, page_size: o.pageSize ?? 12, ordenar: o.ordenar ?? "score", busca: o.busca })}`,
    ),
  imovel: (id: string) => req<ImovelDetalhe>(`/api/imoveis/${encodeURIComponent(id)}`),
  facets: (modulo: string) => req<Facets>(`/api/imoveis/facets?modulo=${modulo}`),
  mapa: (filtros: Filtros) => req<PontoMapa[]>(`/api/imoveis/mapa?${qs(filtros)}`),
  stats: (filtros: Filtros) => req<Stats>(`/api/stats?${qs(filtros)}`),
  bairros: (filtros: Filtros) => req<BairroAgg[]>(`/api/bairros?${qs(filtros)}`),
  liquidez: (filtros: Filtros) => req<LiquidezBairro[]>(`/api/liquidez?${qs(filtros)}`),
  perguntarIA: (pergunta: string, filtros: Filtros) =>
    req<RespostaIA>("/api/ia", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        pergunta,
        filtros: {
          modulo: filtros.modulo,
          cidades: filtros.cidades, bairros: filtros.bairros, tipos: filtros.tipos,
          classificacoes: filtros.classificacoes, score_min: filtros.scoreMin, desconto_min: filtros.descontoMin,
        },
      }),
    }),
};
