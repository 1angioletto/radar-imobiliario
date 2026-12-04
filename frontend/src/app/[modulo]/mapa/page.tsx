"use client";

import dynamic from "next/dynamic";
import { EstadoErro, PageHeader, Skeleton } from "@/components/ui/primitives";
import { useFiltros } from "@/lib/filtros";
import { COR_TOM, num, ROTULO_TOM, type Tom } from "@/lib/format";
import { useMapa, useStats } from "@/lib/queries";

const MapaImoveis = dynamic(() => import("@/components/mapa/MapaImoveis"), {
  ssr: false,
  loading: () => <Skeleton className="size-full rounded-none" />,
});

export default function MapaPage() {
  const { filtros } = useFiltros();
  const { data, error, refetch } = useMapa(filtros);
  const stats = useStats(filtros);
  const total = stats.data?.kpis.total_imoveis;

  return (
    <div className="space-y-4">
      <PageHeader
        titulo="Mapa"
        sub={
          data && total != null
            ? `${num(data.length)} de ${num(total)} imóveis com localização · clique num ponto para ver o imóvel`
            : "Carregando pontos..."
        }
        acao={
          <div className="flex flex-wrap gap-3 text-xs text-muted">
            {(["forte", "media", "fraca", "sem"] as Tom[]).map((t) => (
              <span key={t} className="flex items-center gap-1.5">
                <span className="size-2.5 rounded-full" style={{ background: COR_TOM[t] }} /> {ROTULO_TOM[t]}
              </span>
            ))}
          </div>
        }
      />
      {error ? (
        <EstadoErro mensagem={(error as Error).message} onRetry={() => refetch()} />
      ) : (
        <div className="h-[calc(100dvh-15rem)] min-h-[420px] overflow-hidden rounded-2xl border shadow-card">
          {data ? <MapaImoveis pontos={data} /> : <Skeleton className="size-full rounded-none" />}
        </div>
      )}
    </div>
  );
}
