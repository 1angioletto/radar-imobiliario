import { notFound } from "next/navigation";

export function generateStaticParams() {
  return [{ modulo: "venda" }, { modulo: "aluguel" }];
}

export const dynamicParams = false;

export default async function LayoutModulo({
  children, params,
}: { children: React.ReactNode; params: Promise<{ modulo: string }> }) {
  const { modulo } = await params;
  if (modulo !== "venda" && modulo !== "aluguel") notFound();
  return children;
}
