import { AlertTriangle, SearchX } from "lucide-react";
import { cn } from "@/lib/cn";
import { classificacaoTom, COR_TOM, ROTULO_TOM } from "@/lib/format";

export function Card({ className, ...p }: React.HTMLAttributes<HTMLDivElement>) {
  return <div className={cn("rounded-2xl border bg-surface shadow-card", className)} {...p} />;
}

export function CardHeader({ titulo, sub, acao }: { titulo: string; sub?: string; acao?: React.ReactNode }) {
  return (
    <div className="flex items-start justify-between gap-3 px-5 pt-5">
      <div>
        <h2 className="text-sm font-semibold">{titulo}</h2>
        {sub && <p className="mt-0.5 text-xs text-muted">{sub}</p>}
      </div>
      {acao}
    </div>
  );
}

export function Skeleton({ className }: { className?: string }) {
  return (
    <div className={cn("relative overflow-hidden rounded-lg bg-surface-2", className)}>
      <div className="absolute inset-0 -translate-x-full animate-[shimmer_1.4s_infinite] bg-gradient-to-r from-transparent via-surface-3/60 to-transparent" />
    </div>
  );
}

export function Button({
  variante = "secundario", tamanho = "md", className, ...p
}: React.ButtonHTMLAttributes<HTMLButtonElement> & {
  variante?: "primario" | "secundario" | "fantasma";
  tamanho?: "sm" | "md";
}) {
  return (
    <button
      className={cn(
        "inline-flex items-center justify-center gap-2 rounded-xl font-medium transition-colors disabled:opacity-50",
        tamanho === "sm" ? "h-8 px-3 text-xs" : "h-10 px-4 text-sm",
        variante === "primario" && "bg-brand-strong text-white hover:bg-brand",
        variante === "secundario" && "border bg-surface hover:bg-surface-2",
        variante === "fantasma" && "text-muted hover:bg-surface-2 hover:text-text",
        className,
      )}
      {...p}
    />
  );
}

export function BadgeClassificacao({ valor, className }: { valor: string | null; className?: string }) {
  const tom = classificacaoTom(valor);
  return (
    <span
      className={cn("inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-[11px] font-semibold", className)}
      style={{ color: COR_TOM[tom], background: `color-mix(in srgb, ${COR_TOM[tom]} 14%, transparent)` }}
    >
      <span className="size-1.5 rounded-full" style={{ background: COR_TOM[tom] }} />
      {tom === "sem" ? ROTULO_TOM.sem : `Oportunidade ${ROTULO_TOM[tom].toLowerCase()}`}
    </span>
  );
}

/** Anel de score 0–100, cor pela classificação. */
export function ScoreRing({ score, classificacao, tamanho = 44 }: { score: number | null; classificacao: string | null; tamanho?: number }) {
  const v = Math.max(0, Math.min(100, score ?? 0));
  const r = (tamanho - 6) / 2;
  const c = 2 * Math.PI * r;
  const cor = COR_TOM[classificacaoTom(classificacao)];
  return (
    <div className="relative grid place-items-center" style={{ width: tamanho, height: tamanho }} title={`Score ${Math.round(v)} de 100`}>
      <svg width={tamanho} height={tamanho} className="-rotate-90">
        <circle cx={tamanho / 2} cy={tamanho / 2} r={r} fill="none" stroke="var(--surface-3)" strokeWidth={4} />
        <circle
          cx={tamanho / 2} cy={tamanho / 2} r={r} fill="none" stroke={cor} strokeWidth={4}
          strokeLinecap="round" strokeDasharray={c} strokeDashoffset={c * (1 - v / 100)}
        />
      </svg>
      <span className="tabular absolute text-[13px] font-bold">{score == null ? "—" : Math.round(v)}</span>
    </div>
  );
}

export function EstadoErro({ mensagem, onRetry }: { mensagem: string; onRetry?: () => void }) {
  return (
    <Card className="flex flex-col items-center gap-3 px-6 py-12 text-center">
      <AlertTriangle className="text-danger" />
      <p className="max-w-md text-sm text-muted">{mensagem}</p>
      {onRetry && <Button tamanho="sm" onClick={onRetry}>Tentar de novo</Button>}
    </Card>
  );
}

export function EstadoVazio({ titulo = "Nada encontrado", texto = "Ajuste ou limpe os filtros para ver resultados." }) {
  return (
    <Card className="flex flex-col items-center gap-2 px-6 py-12 text-center">
      <SearchX className="text-muted" />
      <p className="font-medium">{titulo}</p>
      <p className="text-sm text-muted">{texto}</p>
    </Card>
  );
}

export function PageHeader({ titulo, sub, acao }: { titulo: string; sub?: React.ReactNode; acao?: React.ReactNode }) {
  return (
    <header className="flex flex-wrap items-end justify-between gap-4">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">{titulo}</h1>
        {sub && <p className="mt-1 text-sm text-muted">{sub}</p>}
      </div>
      {acao}
    </header>
  );
}
