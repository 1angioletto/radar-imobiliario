import type {
  BairroAgg, Facets, Filtros, ImovelDetalhe, LiquidezBairro, Ordenacao, PaginaImoveis, PontoMapa, RespostaIA, Stats,
} from "@/types";

import { auth } from "@/lib/firebase";

const API = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export interface Conta {
  email: string | null;
  plano: string;
  modulos: string[];
  cidades: string[];
  validade: string | null;
  vencida: boolean;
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

export const api = {
  conta: () => req<Conta>("/api/conta"),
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
