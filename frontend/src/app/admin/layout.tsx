import { Suspense } from "react";
import Protegido from "@/components/shell/Protegido";
import ShellAdmin from "@/components/admin/ShellAdmin";

export const metadata = { title: "Administração · Radar Imobiliário" };

export default function LayoutAdmin({ children }: { children: React.ReactNode }) {
  return (
    <Suspense>
      <Protegido>
        <ShellAdmin>{children}</ShellAdmin>
      </Protegido>
    </Suspense>
  );
}
