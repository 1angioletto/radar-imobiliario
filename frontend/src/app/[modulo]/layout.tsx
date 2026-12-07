import { notFound } from "next/navigation";
import { Suspense } from "react";
import AppShell from "@/components/shell/AppShell";
import Protegido from "@/components/shell/Protegido";

export function generateStaticParams() {
  return [{ modulo: "venda" }, { modulo: "aluguel" }];
}

export const dynamicParams = false;

export default async function LayoutModulo({
  children, params,
}: { children: React.ReactNode; params: Promise<{ modulo: string }> }) {
  const { modulo } = await params;
  if (modulo !== "venda" && modulo !== "aluguel") notFound();
  // Suspense: o Protegido lê a URL (useSearchParams) — exigido no build de produção
  return (
    <Suspense>
      <Protegido>
        <AppShell>{children}</AppShell>
      </Protegido>
    </Suspense>
  );
}
