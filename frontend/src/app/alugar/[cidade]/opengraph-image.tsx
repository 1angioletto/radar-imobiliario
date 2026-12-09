import { ImageResponse } from "next/og";
import { API_URL } from "@/lib/site";

// Prévia do link da página de campanha, com os números da cidade.
export const alt = "Aluguéis abaixo do preço normal do bairro, pelo Radar Imobiliário";
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";
export const revalidate = 1800;

interface Vitrine { cidade: string; total: number; bairros: number; oportunidades_fortes: number }

async function buscar(slug: string): Promise<Vitrine | null> {
  try {
    const res = await fetch(`${API_URL}/api/publico/vitrine/${encodeURIComponent(slug)}?modulo=aluguel`, { next: { revalidate: 1800 } });
    return res.ok ? await res.json() : null;
  } catch {
    return null;
  }
}

const n = (v: number) => v.toLocaleString("pt-BR");

export default async function Image({ params }: { params: Promise<{ cidade: string }> }) {
  const { cidade } = await params;
  const v = await buscar(cidade);
  const nome = v?.cidade ?? cidade.split("-").map((p) => p.charAt(0).toUpperCase() + p.slice(1)).join(" ");
  const numeros = v
    ? [
        { valor: n(v.total), rotulo: "aluguéis analisados" },
        { valor: n(v.bairros), rotulo: "bairros comparados" },
        { valor: n(v.oportunidades_fortes), rotulo: "abaixo do normal" },
      ]
    : [];
  return new ImageResponse(
    (
      <div style={{ width: "100%", height: "100%", display: "flex", flexDirection: "column", justifyContent: "space-between", padding: 64, background: "linear-gradient(135deg, #205C13 0%, #093007 70%)", color: "white" }}>
        <div style={{ display: "flex", alignItems: "center", gap: 18 }}>
          <div style={{ width: 56, height: 56, borderRadius: 28, border: "7px solid #F78524", display: "flex", alignItems: "center", justifyContent: "center" }}>
            <div style={{ width: 16, height: 16, borderRadius: 8, background: "#F78524" }} />
          </div>
          <div style={{ fontSize: 34, fontWeight: 700, letterSpacing: 4 }}>RADAR IMOBILIÁRIO</div>
        </div>
        <div style={{ display: "flex", flexDirection: "column" }}>
          <div style={{ fontSize: 68, fontWeight: 700, lineHeight: 1.05 }}>{`Aluguel em ${nome}:`}</div>
          <div style={{ fontSize: 68, fontWeight: 700, lineHeight: 1.05, color: "#F78524" }}>abaixo do preço do bairro</div>
        </div>
        <div style={{ display: "flex", gap: 24 }}>
          {numeros.length ? (
            numeros.map((x) => (
              <div key={x.rotulo} style={{ display: "flex", flexDirection: "column", background: "#F2E8DF", color: "#093007", borderRadius: 24, padding: "18px 30px" }}>
                <div style={{ fontSize: 52, fontWeight: 700 }}>{x.valor}</div>
                <div style={{ fontSize: 24 }}>{x.rotulo}</div>
              </div>
            ))
          ) : (
            <div style={{ display: "flex", fontSize: 32, opacity: 0.9 }}>Atualizado todos os dias. Teste 7 dias grátis.</div>
          )}
        </div>
      </div>
    ),
    size,
  );
}
