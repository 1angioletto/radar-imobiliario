import { ImageResponse } from "next/og";

// Prévia do link no WhatsApp, Instagram, Facebook e LinkedIn.
export const alt = "Radar Imobiliário: não pague mais do que o bairro vale";
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";

export default function Image() {
  return new ImageResponse(
    (
      <div style={{ width: "100%", height: "100%", display: "flex", flexDirection: "column", justifyContent: "space-between", padding: 72, background: "linear-gradient(135deg, #205C13 0%, #093007 70%)", color: "white" }}>
        <div style={{ display: "flex", alignItems: "center", gap: 20 }}>
          <div style={{ width: 64, height: 64, borderRadius: 32, border: "8px solid #F78524", display: "flex", alignItems: "center", justifyContent: "center" }}>
            <div style={{ width: 18, height: 18, borderRadius: 9, background: "#F78524" }} />
          </div>
          <div style={{ display: "flex", flexDirection: "column" }}>
            <div style={{ fontSize: 40, fontWeight: 700, letterSpacing: 4 }}>RADAR</div>
            <div style={{ fontSize: 22, color: "#F78524", letterSpacing: 8 }}>IMOBILIÁRIO</div>
          </div>
        </div>
        <div style={{ display: "flex", flexDirection: "column" }}>
          <div style={{ fontSize: 76, fontWeight: 700, lineHeight: 1.05 }}>Não pague mais do que</div>
          <div style={{ fontSize: 76, fontWeight: 700, lineHeight: 1.05, color: "#F78524" }}>o bairro vale.</div>
          <div style={{ fontSize: 32, marginTop: 24, opacity: 0.9 }}>Cada imóvel comparado com o preço normal do bairro. Atualizado todos os dias.</div>
        </div>
        <div style={{ display: "flex", alignSelf: "flex-start", background: "#F78524", color: "#093007", fontSize: 30, fontWeight: 700, padding: "14px 32px", borderRadius: 40 }}>
          Teste 7 dias grátis
        </div>
      </div>
    ),
    size,
  );
}
