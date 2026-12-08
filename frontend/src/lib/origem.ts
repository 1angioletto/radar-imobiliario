// De onde veio o visitante (links de campanha com utm_*). Guarda o 1º toque no
// navegador e manda junto no cadastro. Qualquer falha aqui é ignorada: nunca
// pode atrapalhar o cadastro.

const CHAVE = "radar.origem";
const CHAVE_FBCLID = "radar.fbclid"; // clique do anúncio da Meta (vale o último), para a API de Conversões
const CAMPOS = ["utm_source", "utm_medium", "utm_campaign", "utm_content", "utm_term"] as const;

export type Origem = Partial<Record<(typeof CAMPOS)[number] | "pagina", string>>;

export function capturarOrigem(): void {
  try {
    const fbclid = new URLSearchParams(window.location.search).get("fbclid")?.trim();
    if (fbclid && fbclid.length <= 500) localStorage.setItem(CHAVE_FBCLID, JSON.stringify({ v: fbclid, t: Date.now() }));
    if (localStorage.getItem(CHAVE)) return; // vale o 1º toque
    const params = new URLSearchParams(window.location.search);
    const origem: Origem = {};
    for (const c of CAMPOS) {
      const v = params.get(c)?.trim().slice(0, 100);
      if (v) origem[c] = v;
    }
    if (!Object.keys(origem).length) return;
    origem.pagina = window.location.pathname.slice(0, 100);
    localStorage.setItem(CHAVE, JSON.stringify(origem));
  } catch {
    // sem localStorage (modo privado etc.): segue sem origem
  }
}

/** fbclid do último clique em anúncio da Meta, com o horário do clique. */
export function lerFbclid(): { v: string; t: number } | undefined {
  try {
    const salvo = JSON.parse(localStorage.getItem(CHAVE_FBCLID) ?? "null");
    return typeof salvo?.v === "string" && typeof salvo?.t === "number" ? salvo : undefined;
  } catch {
    return undefined;
  }
}

export function lerOrigem(): Origem | undefined {
  try {
    capturarOrigem(); // garante a leitura mesmo se chegou direto no cadastro
    const salvo = localStorage.getItem(CHAVE);
    return salvo ? (JSON.parse(salvo) as Origem) : undefined;
  } catch {
    return undefined;
  }
}
