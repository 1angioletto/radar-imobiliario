/** @type {import('next').NextConfig} */
const nextConfig = {
  output: "standalone",
  // A raiz abre o módulo de venda (redirect real, fora do streaming da página)
  async redirects() {
    return [{ source: "/", destination: "/venda", permanent: false }];
  },
  images: {
    // imagens vêm de portais de anúncios diversos
    remotePatterns: [{ protocol: "https", hostname: "**" }],
  },
};

export default nextConfig;
