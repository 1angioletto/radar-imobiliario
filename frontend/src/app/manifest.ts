import type { MetadataRoute } from "next";

// Permite "Adicionar à tela inicial" no celular, com ícone e cor da marca.
export default function manifest(): MetadataRoute.Manifest {
  return {
    name: "Radar Imobiliário",
    short_name: "Radar",
    description: "Imóveis comparados com o preço normal do bairro. Aluguel e venda, atualizado todos os dias.",
    start_url: "/",
    display: "standalone",
    background_color: "#093007",
    theme_color: "#093007",
    lang: "pt-BR",
    icons: [
      { src: "/icone-192.png", sizes: "192x192", type: "image/png" },
      { src: "/icone-512.png", sizes: "512x512", type: "image/png" },
      { src: "/icone-maskable-512.png", sizes: "512x512", type: "image/png", purpose: "maskable" },
    ],
  };
}
