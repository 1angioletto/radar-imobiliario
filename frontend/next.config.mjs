/** @type {import('next').NextConfig} */
const nextConfig = {
  output: "standalone",
  images: {
    // imagens vêm de portais de anúncios diversos
    remotePatterns: [{ protocol: "https", hostname: "**" }],
  },
};

export default nextConfig;
