"use client";

import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import type { Filtros, Ordenacao } from "@/types";

// keepPreviousData: ao trocar filtro, a tela mantém os dados anteriores
// (esmaecidos) em vez de piscar um spinner.
export const useStats = (f: Filtros) =>
  useQuery({ queryKey: ["stats", f], queryFn: () => api.stats(f), placeholderData: keepPreviousData });

export const useBairros = (f: Filtros) =>
  useQuery({ queryKey: ["bairros", f], queryFn: () => api.bairros(f), placeholderData: keepPreviousData });

export const useImoveis = (f: Filtros, o: { page: number; pageSize: number; ordenar: Ordenacao; busca: string }) =>
  useQuery({ queryKey: ["imoveis", f, o], queryFn: () => api.imoveis(f, o), placeholderData: keepPreviousData });

export const useLiquidez = (f: Filtros) =>
  useQuery({ queryKey: ["liquidez", f], queryFn: () => api.liquidez(f), placeholderData: keepPreviousData });

export const useMapa = (f: Filtros) =>
  useQuery({ queryKey: ["mapa", f], queryFn: () => api.mapa(f), placeholderData: keepPreviousData });

export const useFacets = (modulo: string) =>
  useQuery({ queryKey: ["facets", modulo], queryFn: () => api.facets(modulo), staleTime: 30 * 60_000 });

export const useImovel = (id: string | null) =>
  useQuery({ queryKey: ["imovel", id], queryFn: () => api.imovel(id!), enabled: !!id });
