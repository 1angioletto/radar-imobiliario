"use client";

import Link from "next/link";
import { leadCampanha } from "@/lib/rastreio";

/** Link para o cadastro na página de campanha: mesmo visual, mas avisa a Meta (evento Lead) no toque. */
export default function LinkCadastro({
  href,
  cidade,
  className,
  children,
}: {
  href: string;
  cidade: string;
  className?: string;
  children: React.ReactNode;
}) {
  return (
    <Link href={href} className={className} onClick={() => leadCampanha(cidade)}>
      {children}
    </Link>
  );
}
