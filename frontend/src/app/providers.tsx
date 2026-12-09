"use client";

import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { ThemeProvider } from "next-themes";
import { NuqsAdapter } from "nuqs/adapters/next/app";
import { useEffect, useState } from "react";
import AvisoCookies from "@/components/AvisoCookies";
import { AuthProvider } from "@/lib/auth";
import { ErroApi } from "@/lib/api";
import { capturarOrigem } from "@/lib/origem";

export default function Providers({ children }: { children: React.ReactNode }) {
  const [client] = useState(
    () =>
      new QueryClient({
        defaultOptions: {
          queries: {
            staleTime: 5 * 60_000,
            refetchOnWindowFocus: false,
            // erro de login/plano não melhora tentando de novo
            retry: (n, e) => !(e instanceof ErroApi && [401, 402, 403].includes(e.status)) && n < 1,
          },
        },
      }),
  );
  useEffect(capturarOrigem, []); // utm_* do link de campanha, em qualquer página de entrada
  return (
    <ThemeProvider attribute="class" defaultTheme="system" enableSystem disableTransitionOnChange>
      <QueryClientProvider client={client}>
        <NuqsAdapter>
          <AuthProvider>{children}</AuthProvider>
          <AvisoCookies />
        </NuqsAdapter>
      </QueryClientProvider>
    </ThemeProvider>
  );
}
