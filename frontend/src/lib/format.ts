export function moeda(valor: number | null | undefined): string {
  if (valor == null || isNaN(valor)) return "—";
  return valor.toLocaleString("pt-BR", { style: "currency", currency: "BRL", maximumFractionDigits: 0 });
}

export function moedaAbrev(valor: number | null | undefined): string {
  if (valor == null || isNaN(valor)) return "—";
  if (valor >= 1_000_000) return `R$ ${(valor / 1_000_000).toFixed(2).replace(".", ",").replace(/,?0+$/, "")} mi`;
  if (valor >= 1_000) return `R$ ${Math.round(valor / 1_000)} mil`;
  return `R$ ${Math.round(valor)}`;
}

export function pct(valor: number | null | undefined, casas = 1): string {
  if (valor == null || isNaN(valor)) return "—";
  return `${valor.toFixed(casas).replace(".", ",")}%`;
}

export function num(valor: number | null | undefined, casas = 0): string {
  if (valor == null || isNaN(valor)) return "—";
  return valor.toLocaleString("pt-BR", { maximumFractionDigits: casas });
}

export function dias(valor: number | null | undefined): string {
  if (valor == null) return "—";
  if (valor < 1) return "hoje";
  if (valor < 60) return `${valor} dias`;
  if (valor < 730) return `${Math.round(valor / 30)} meses`;
  return `${(valor / 365).toFixed(1).replace(".", ",")} anos`;
}

export type Tom = "forte" | "media" | "fraca" | "sem";

export function classificacaoTom(classificacao: string | null | undefined): Tom {
  const t = (classificacao ?? "").toUpperCase();
  if (t.includes("SEM")) return "sem";
  if (t.includes("FORTE")) return "forte";
  if (t.includes("MÉDIA") || t.includes("MEDIA")) return "media";
  return "fraca";
}

export const ROTULO_TOM: Record<Tom, string> = {
  forte: "Forte",
  media: "Média",
  fraca: "Fraca",
  sem: "Sem oportunidade",
};

/** Cor CSS (token) do tom — funciona em SVG, canvas do mapa e Tailwind arbitrário. */
export const COR_TOM: Record<Tom, string> = {
  forte: "var(--forte)",
  media: "var(--media)",
  fraca: "var(--fraca)",
  sem: "var(--sem)",
};

/** Centavos → "R$ 49,90". */
export function precoCentavos(centavos: number): string {
  return (centavos / 100).toLocaleString("pt-BR", { style: "currency", currency: "BRL" });
}
