import { cn } from "@/lib/cn";
import { Card, Skeleton } from "./primitives";

export default function Kpi({
  rotulo, valor, detalhe, Icone, destaque = false, carregando = false,
}: {
  rotulo: string; valor: React.ReactNode; detalhe?: React.ReactNode; Icone: React.ElementType; destaque?: boolean; carregando?: boolean;
}) {
  return (
    <Card className={cn("p-4 sm:p-5", destaque && "border-brand/30 bg-gradient-to-br from-brand-soft to-surface")}>
      <div className="flex items-center justify-between">
        <p className="text-xs font-medium text-muted">{rotulo}</p>
        <Icone size={16} className={destaque ? "text-brand-strong dark:text-brand" : "text-muted"} />
      </div>
      {carregando ? (
        <Skeleton className="mt-3 h-8 w-24" />
      ) : (
        <p className="tabular mt-2 text-2xl font-semibold tracking-tight sm:text-[28px]">{valor}</p>
      )}
      {detalhe && <p className="mt-1 text-xs text-muted">{detalhe}</p>}
    </Card>
  );
}
