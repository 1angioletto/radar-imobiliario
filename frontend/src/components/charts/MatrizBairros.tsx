"use client";

import { CartesianGrid, ReferenceLine, ResponsiveContainer, Scatter, ScatterChart, Tooltip, XAxis, YAxis, ZAxis } from "recharts";
import { moeda, num, pct } from "@/lib/format";
import type { BairroAgg } from "@/types";

export default function MatrizBairros({ bairros, onSelecionar }: { bairros: BairroAgg[]; onSelecionar: (b: string) => void }) {
  const dados = bairros
    .filter((b) => b.qtd_imoveis >= 2 && b.desconto_medio != null && b.score_medio != null)
    .map((b) => ({ ...b, x: Math.max(-60, Math.min(80, b.desconto_medio!)), y: b.score_medio! }));

  return (
    <ResponsiveContainer width="100%" height={340}>
      <ScatterChart margin={{ top: 10, right: 16, bottom: 18, left: 0 }}>
        <CartesianGrid stroke="var(--border)" strokeDasharray="3 3" />
        <XAxis type="number" dataKey="x" name="Desconto" unit="%" tick={{ fill: "var(--muted)", fontSize: 11 }} stroke="var(--border)"
          label={{ value: "Desconto médio vs. mediana", position: "insideBottom", offset: -10, fill: "var(--muted)", fontSize: 11 }} />
        <YAxis type="number" dataKey="y" name="Score" domain={[0, 100]} tick={{ fill: "var(--muted)", fontSize: 11 }} stroke="var(--border)" width={36} />
        <ZAxis type="number" dataKey="qtd_imoveis" range={[40, 500]} />
        <ReferenceLine x={0} stroke="var(--muted)" strokeOpacity={0.5} />
        <ReferenceLine y={65} stroke="var(--forte)" strokeOpacity={0.5} strokeDasharray="4 4" />
        <Tooltip
          cursor={{ strokeDasharray: "3 3" }}
          content={({ payload }) => {
            const b = payload?.[0]?.payload as (BairroAgg & { x: number }) | undefined;
            if (!b) return null;
            return (
              <div className="rounded-xl border bg-surface p-3 text-xs shadow-card">
                <p className="font-semibold">{b.bairro}</p>
                <p className="text-muted">{b.cidade} · {b.qtd_imoveis} imóveis</p>
                <p className="mt-1">Score {num(b.score_medio, 0)} · desconto {pct(b.desconto_medio, 0)}</p>
                <p>{moeda(b.preco_m2_medio)}/m²</p>
              </div>
            );
          }}
        />
        <Scatter data={dados} fill="var(--brand)" fillOpacity={0.55} stroke="var(--brand-strong)" onClick={(p) => onSelecionar((p as unknown as BairroAgg).bairro)} className="cursor-pointer" />
      </ScatterChart>
    </ResponsiveContainer>
  );
}
