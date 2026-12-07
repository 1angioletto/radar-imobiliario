# Marketing — como os agentes se conectam

Os agentes não conversam diretamente: cada um lê o que o anterior escreveu nesta pasta.
O comando `/campanha` roda o ciclo inteiro em ordem.

```
midia ──relatorios/──▶ marketing ──briefings/──▶ criacao ──pecas/──▶ midia (agenda p/ revisão)
  ▲                                                                       │
  └──────────────────────── mede o resultado na semana seguinte ──────────┘
```

| Pasta | Quem escreve | Quem lê |
|---|---|---|
| `relatorios/AAAA-MM-DD.md` | midia | marketing |
| `briefings/AAAA-MM-DD-tema.md` | marketing | criacao, midia |
| `pecas/AAAA-MM-DD-tema.md` | criacao (links do Canva) | midia |
| `marca.md` | você | todos |

**Status do briefing:** `rascunho` → `pronto-para-criacao` → `pronto-para-midia` → `agendado-para-revisao` → `publicado`.

Nada é publicado sozinho: o agente `midia` só agenda **para revisão** no Metricool. Quem aprova é você.
