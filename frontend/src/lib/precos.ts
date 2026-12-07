import type { TabelaPrecos } from "@/lib/api";

/** Mesmo cálculo de backend/app/services/precos.py (o servidor é quem cobra). */
export function cotar(t: TabelaPrecos, modulos: string[], cidades: number, usuarios: number) {
  const porCidade = modulos.reduce((s, m) => s + (t.modulos[m as keyof TabelaPrecos["modulos"]] ?? 0), 0);
  const subtotal = porCidade * cidades;
  const descontoPct = modulos.length === 2 ? t.desconto_pacote_pct : 0;
  const desconto = Math.round((subtotal * descontoPct) / 100);
  const extras = Math.max(0, usuarios - t.usuarios_incluidos);
  const valorUsuarios = extras * t.preco_usuario_extra;
  return { porCidade, subtotal, descontoPct, desconto, extras, valorUsuarios, total: subtotal - desconto + valorUsuarios };
}

export const aVenda = (t: TabelaPrecos | undefined, m: string) => !!t && (t.modulos[m as keyof TabelaPrecos["modulos"]] ?? 0) > 0;
