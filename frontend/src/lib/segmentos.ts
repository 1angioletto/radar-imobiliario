import { Building2, Handshake, House, TrendingUp, type LucideIcon } from "lucide-react";

/** Perfil escolhido no cadastro (espelha SEGMENTOS em backend/app/auth.py). */
export type Segmento = "pessoa" | "imobiliaria" | "corretor" | "investidor";

export const SEGMENTOS: { id: Segmento; rotulo: string; curto: string; detalhe: string; Icone: LucideIcon }[] = [
  { id: "pessoa", rotulo: "Procuro imóvel para morar", curto: "Público final", detalhe: "Aluguéis abaixo do preço do bairro", Icone: House },
  { id: "imobiliaria", rotulo: "Imobiliária", curto: "Imobiliária", detalhe: "Venda e aluguel, oportunidades e termômetro", Icone: Building2 },
  { id: "corretor", rotulo: "Corretor(a)", curto: "Corretor", detalhe: "Venda e aluguel para captar e negociar", Icone: Handshake },
  { id: "investidor", rotulo: "Investidor(a)", curto: "Investidor", detalhe: "Imóveis abaixo do preço e rentabilidade", Icone: TrendingUp },
];

export const ehSegmento = (v: string | null | undefined): v is Segmento => SEGMENTOS.some((s) => s.id === v);

export const rotuloSegmento = (v: string | null | undefined) => SEGMENTOS.find((s) => s.id === v)?.curto ?? "Sem perfil";

/** Primeira página que o plano libera (público final começa no Aluguel). */
export const inicioPorModulos = (modulos: string[]) => (modulos.includes("venda") || !modulos.length ? "/venda" : "/aluguel");
