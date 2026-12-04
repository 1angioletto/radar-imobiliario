"use client";

import { useQuery, useQueryClient } from "@tanstack/react-query";
import { onIdTokenChanged, signOut, type User } from "firebase/auth";
import { createContext, useContext, useEffect, useState } from "react";
import { api } from "@/lib/api";
import { auth } from "@/lib/firebase";

interface Sessao {
  usuario: User | null;
  carregando: boolean;
  sair: () => Promise<void>;
}

const Contexto = createContext<Sessao>({ usuario: null, carregando: true, sair: async () => {} });

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [usuario, setUsuario] = useState<User | null>(null);
  const [carregando, setCarregando] = useState(true);
  const queryClient = useQueryClient();

  useEffect(
    () =>
      onIdTokenChanged(auth, (u) => {
        setUsuario(u);
        setCarregando(false);
      }),
    [],
  );

  const sair = async () => {
    await signOut(auth);
    queryClient.clear(); // dados de um usuário não podem aparecer para o próximo
  };

  return <Contexto.Provider value={{ usuario, carregando, sair }}>{children}</Contexto.Provider>;
}

export const useSessao = () => useContext(Contexto);

/** Plano do usuário logado (módulos, cidades, validade). */
export function useConta() {
  const { usuario } = useSessao();
  return useQuery({
    queryKey: ["conta", usuario?.uid],
    queryFn: api.conta,
    enabled: !!usuario,
    staleTime: 60_000,
  });
}
