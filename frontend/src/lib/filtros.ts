"use client";

import { useParams } from "next/navigation";
import { parseAsArrayOf, parseAsInteger, parseAsString, useQueryStates } from "nuqs";
import type { Filtros, Modulo } from "@/types";

/** Módulo atual vem da rota: /venda/... ou /aluguel/... */
export function useModulo(): Modulo {
  const { modulo } = useParams<{ modulo?: string }>();
  return modulo === "aluguel" ? "aluguel" : "venda";
}

/** Filtros globais vivem na URL: links compartilháveis e voltar/avançar funcionam. */
export const parsersFiltros = {
  cidades: parseAsArrayOf(parseAsString).withDefault([]),
  bairros: parseAsArrayOf(parseAsString).withDefault([]),
  tipos: parseAsArrayOf(parseAsString).withDefault([]),
  classificacoes: parseAsArrayOf(parseAsString).withDefault([]),
  score: parseAsInteger.withDefault(0),
  desconto: parseAsInteger.withDefault(0),
};

export function useFiltros() {
  const [q, setQ] = useQueryStates(parsersFiltros, { history: "replace" });
  const modulo = useModulo();

  const filtros: Filtros = {
    modulo,
    cidades: q.cidades,
    bairros: q.bairros,
    tipos: q.tipos,
    classificacoes: q.classificacoes,
    scoreMin: q.score,
    descontoMin: q.desconto,
  };

  const ativos =
    q.cidades.length + q.bairros.length + q.tipos.length + q.classificacoes.length +
    (q.score > 0 ? 1 : 0) + (q.desconto > 0 ? 1 : 0);

  const limpar = () =>
    setQ({ cidades: null, bairros: null, tipos: null, classificacoes: null, score: null, desconto: null });

  return { filtros, q, setQ, ativos, limpar, modulo };
}

/** Imóvel aberto no painel de detalhe (?imovel=ID) — também compartilhável. */
export const parserImovel = { imovel: parseAsString };
