import { Suspense } from "react";
import Protegido from "@/components/shell/Protegido";

export const metadata = { title: "Planos · Radar Imobiliário" };

export default function LayoutPlanos({ children }: { children: React.ReactNode }) {
  // Suspense: o Protegido e a página leem a URL (useSearchParams)
  return (
    <Suspense>
      <Protegido>{children}</Protegido>
    </Suspense>
  );
}
