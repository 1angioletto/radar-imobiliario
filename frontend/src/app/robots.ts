import type { MetadataRoute } from "next";
import { SITE_URL } from "@/lib/site";

export default function robots(): MetadataRoute.Robots {
  return {
    rules: {
      userAgent: "*",
      allow: "/",
      // área logada e administrativa: não aparece no Google
      disallow: ["/venda", "/aluguel", "/admin", "/entrar"],
    },
    sitemap: `${SITE_URL}/sitemap.xml`,
  };
}
