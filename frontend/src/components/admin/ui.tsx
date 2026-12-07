import type { Situacao } from "@/lib/api";
import { cn } from "@/lib/cn";

export const ROTULO_SITUACAO: Record<Situacao, string> = {
  teste: "Em teste",
  ativo: "Ativo",
  vencendo: "Vence em breve",
  vencido: "Vencido",
  desativado: "Desativado",
};

const COR: Record<Situacao, string> = {
  teste: "#0284c7",
  ativo: "var(--forte)",
  vencendo: "#d97706",
  vencido: "var(--danger)",
  desativado: "var(--sem)",
};

export function BadgeSituacao({ s }: { s: Situacao }) {
  return (
    <span
      className="inline-flex items-center gap-1.5 rounded-full px-2 py-0.5 text-[11px] font-semibold whitespace-nowrap"
      style={{ color: COR[s], background: `color-mix(in srgb, ${COR[s]} 14%, transparent)` }}
    >
      <span className="size-1.5 rounded-full" style={{ background: COR[s] }} />
      {ROTULO_SITUACAO[s]}
    </span>
  );
}

export function Campo({ rotulo, dica, children }: { rotulo: string; dica?: string; children: React.ReactNode }) {
  return (
    <label className="block">
      <span className="text-sm font-medium">{rotulo}</span>
      {children}
      {dica && <span className="mt-1 block text-xs text-muted">{dica}</span>}
    </label>
  );
}

export const inputCls =
  "mt-1.5 h-10 w-full rounded-xl border bg-surface px-3 text-sm outline-none placeholder:text-muted focus:border-brand/60";

export function Chips<T extends string>({
  opcoes, valor, onChange, rotulo = (v: T) => v,
}: { opcoes: readonly T[]; valor: T[]; onChange: (v: T[]) => void; rotulo?: (v: T) => string }) {
  return (
    <div className="mt-1.5 flex flex-wrap gap-1.5">
      {opcoes.map((o) => {
        const on = valor.includes(o);
        return (
          <button
            key={o}
            type="button"
            onClick={() => onChange(on ? valor.filter((x) => x !== o) : [...valor, o])}
            className={cn(
              "h-8 rounded-full border px-3 text-xs transition-colors",
              on ? "border-brand-strong bg-brand-strong text-white" : "bg-surface hover:bg-surface-2",
            )}
          >
            {rotulo(o)}
          </button>
        );
      })}
    </div>
  );
}

export function dataBr(iso: string | null | undefined) {
  if (!iso) return "—";
  return new Date(iso.length === 10 ? `${iso}T12:00:00` : iso).toLocaleDateString("pt-BR");
}

export function tempoRelativo(iso: string | null | undefined) {
  if (!iso) return "nunca";
  const dias = Math.floor((Date.now() - new Date(iso).getTime()) / 86_400_000);
  if (dias < 1) return "hoje";
  if (dias === 1) return "ontem";
  if (dias < 30) return `há ${dias} dias`;
  return dataBr(iso);
}

export const moedaCentavos = (c: number) =>
  (c / 100).toLocaleString("pt-BR", { style: "currency", currency: "BRL" });
