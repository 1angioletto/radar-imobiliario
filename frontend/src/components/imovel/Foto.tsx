"use client";

import { Home } from "lucide-react";
import { useState } from "react";
import { cn } from "@/lib/cn";

/** <img> simples: fotos vêm de CDNs de portais (sem otimização do Next). */
export default function Foto({ src, alt, className }: { src: string | null | undefined; alt: string; className?: string }) {
  const [erro, setErro] = useState(false);
  if (!src || erro) {
    return (
      <div className={cn("grid place-items-center bg-surface-2 text-muted", className)}>
        <Home size={26} />
      </div>
    );
  }
  // eslint-disable-next-line @next/next/no-img-element
  return <img src={src} alt={alt} loading="lazy" referrerPolicy="no-referrer" onError={() => setErro(true)} className={cn("object-cover", className)} />;
}
