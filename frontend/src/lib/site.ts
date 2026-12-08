// Endereço público do site (links absolutos do sitemap, robots e prévia do WhatsApp).
// Ao trocar para domínio próprio, basta mudar NEXT_PUBLIC_SITE_URL no .env.production.
export const SITE_URL = (process.env.NEXT_PUBLIC_SITE_URL ?? "https://radar-imobiliario-726278936008.us-central1.run.app").replace(/\/+$/, "");

export const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

/** Cidades atendidas no aluguel, para o sitemap. Sem API, devolve lista vazia. */
export async function cidadesPublicas(): Promise<{ cidade: string; slug: string }[]> {
  try {
    const res = await fetch(`${API_URL}/api/publico/cidades?modulo=aluguel`, { next: { revalidate: 86400 } });
    return res.ok ? await res.json() : [];
  } catch {
    return [];
  }
}
