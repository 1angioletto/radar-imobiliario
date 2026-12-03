"use client";

import { useQueryStates } from "nuqs";
import { parserImovel } from "@/lib/filtros";

export function useAbrirImovel() {
  const [{ imovel }, set] = useQueryStates(parserImovel, { history: "push" });
  return { aberto: imovel, abrir: (id: string) => set({ imovel: id }), fechar: () => set({ imovel: null }) };
}
