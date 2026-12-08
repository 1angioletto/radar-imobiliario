import type { MetadataRoute } from "next";
import { cidadesPublicas, SITE_URL } from "@/lib/site";

export const revalidate = 86400; // a lista de cidades muda pouco

export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  const cidades = await cidadesPublicas();
  return [
    { url: SITE_URL, changeFrequency: "weekly", priority: 1 },
    ...cidades.map((c) => ({
      url: `${SITE_URL}/alugar/${c.slug}`,
      changeFrequency: "daily" as const,
      priority: 0.9,
    })),
    { url: `${SITE_URL}/planos`, changeFrequency: "monthly", priority: 0.6 },
    { url: `${SITE_URL}/termos`, changeFrequency: "yearly", priority: 0.2 },
    { url: `${SITE_URL}/privacidade`, changeFrequency: "yearly", priority: 0.2 },
  ];
}
