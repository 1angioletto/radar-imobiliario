"use client";

import { useEffect, useRef } from "react";

/**
 * Fundo animado do login: uma "rede neural" de pontos, casinhas e chaves que
 * flutuam, se ligam por linhas quando próximos e são atraídos pelo mouse.
 *
 * Canvas 2D puro (sem lib). Pausa com a aba oculta, respeita
 * prefers-reduced-motion (desenha um quadro estático) e se ajusta ao tamanho
 * do painel e à densidade de pixels da tela.
 */

type Forma = "ponto" | "casa" | "chave";

interface No {
  x: number;
  y: number;
  vx: number;
  vy: number;
  forma: Forma;
  tam: number;
  giro: number;
  vGiro: number;
  cor: string;
  fase: number;
}

const CORES = ["#6ee7b7", "#34d399", "#a7f3d0", "#fcd34d"]; // esmeraldas + um toque âmbar
const DIST_LIGACAO = 135;
const RAIO_MOUSE = 190;

function sortearForma(): Forma {
  const r = Math.random();
  return r < 0.62 ? "ponto" : r < 0.82 ? "casa" : "chave";
}

function criarNo(w: number, h: number): No {
  const forma = sortearForma();
  const ang = Math.random() * Math.PI * 2;
  const vel = 0.12 + Math.random() * 0.22;
  return {
    x: Math.random() * w,
    y: Math.random() * h,
    vx: Math.cos(ang) * vel,
    vy: Math.sin(ang) * vel,
    forma,
    tam: forma === "ponto" ? 1.4 + Math.random() * 1.4 : 9 + Math.random() * 7,
    giro: (Math.random() - 0.5) * 0.6,
    vGiro: (Math.random() - 0.5) * 0.004,
    cor: CORES[Math.random() < 0.85 ? Math.floor(Math.random() * 3) : 3],
    fase: Math.random() * Math.PI * 2,
  };
}

function desenharCasa(ctx: CanvasRenderingContext2D, s: number) {
  // telhado + corpo + porta, centrado na origem
  ctx.beginPath();
  ctx.moveTo(-s, -s * 0.05);
  ctx.lineTo(0, -s);
  ctx.lineTo(s, -s * 0.05);
  ctx.moveTo(-s * 0.72, -s * 0.28);
  ctx.lineTo(-s * 0.72, s * 0.8);
  ctx.lineTo(s * 0.72, s * 0.8);
  ctx.lineTo(s * 0.72, -s * 0.28);
  ctx.moveTo(-s * 0.2, s * 0.8);
  ctx.lineTo(-s * 0.2, s * 0.25);
  ctx.lineTo(s * 0.2, s * 0.25);
  ctx.lineTo(s * 0.2, s * 0.8);
  ctx.stroke();
}

function desenharChave(ctx: CanvasRenderingContext2D, s: number) {
  // argola + haste + dentes
  ctx.beginPath();
  ctx.arc(-s * 0.55, 0, s * 0.42, 0, Math.PI * 2);
  ctx.moveTo(-s * 0.13, 0);
  ctx.lineTo(s, 0);
  ctx.moveTo(s * 0.62, 0);
  ctx.lineTo(s * 0.62, s * 0.34);
  ctx.moveTo(s * 0.88, 0);
  ctx.lineTo(s * 0.88, s * 0.26);
  ctx.stroke();
}

export default function RedeImoveis() {
  const canvasRef = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    const pai = canvas?.parentElement;
    const ctx = canvas?.getContext("2d");
    if (!canvas || !pai || !ctx) return;

    const reduzir = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    let w = 0, h = 0, dpr = 1;
    let nos: No[] = [];
    const mouse = { x: -9999, y: -9999, ativo: false };
    let raf = 0;

    const redimensionar = () => {
      const r = pai.getBoundingClientRect();
      dpr = Math.min(window.devicePixelRatio || 1, 2);
      w = r.width;
      h = r.height;
      canvas.width = Math.round(w * dpr);
      canvas.height = Math.round(h * dpr);
      canvas.style.width = `${w}px`;
      canvas.style.height = `${h}px`;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      // densidade proporcional à área, com teto para não pesar
      const alvo = Math.min(95, Math.max(35, Math.round((w * h) / 9500)));
      while (nos.length < alvo) nos.push(criarNo(w, h));
      nos = nos.slice(0, alvo);
      for (const n of nos) {
        n.x = Math.min(n.x, w);
        n.y = Math.min(n.y, h);
      }
    };

    const passo = (t: number) => {
      ctx.clearRect(0, 0, w, h);

      // movimento: deriva + atração suave ao mouse + rebote nas bordas
      for (const n of nos) {
        if (mouse.ativo) {
          const dx = mouse.x - n.x, dy = mouse.y - n.y;
          const d = Math.hypot(dx, dy);
          if (d < RAIO_MOUSE && d > 1) {
            const f = (1 - d / RAIO_MOUSE) * 0.035;
            n.vx += (dx / d) * f;
            n.vy += (dy / d) * f;
          }
        }
        // atrito leve: volta à velocidade de cruzeiro depois de atraído
        const v = Math.hypot(n.vx, n.vy);
        const maxV = mouse.ativo ? 1.6 : 0.45;
        if (v > maxV) { n.vx *= maxV / v; n.vy *= maxV / v; }
        n.vx *= 0.995; n.vy *= 0.995;
        if (v < 0.08) { n.vx += (Math.random() - 0.5) * 0.02; n.vy += (Math.random() - 0.5) * 0.02; }

        n.x += n.vx; n.y += n.vy;
        n.giro += n.vGiro;
        if (n.x < -20) n.x = w + 20; else if (n.x > w + 20) n.x = -20;
        if (n.y < -20) n.y = h + 20; else if (n.y > h + 20) n.y = -20;
      }

      // ligações entre nós próximos
      ctx.lineWidth = 1;
      for (let i = 0; i < nos.length; i++) {
        const a = nos[i];
        for (let j = i + 1; j < nos.length; j++) {
          const b = nos[j];
          const dx = a.x - b.x, dy = a.y - b.y;
          const d2 = dx * dx + dy * dy;
          if (d2 < DIST_LIGACAO * DIST_LIGACAO) {
            const alfa = (1 - Math.sqrt(d2) / DIST_LIGACAO) * 0.32;
            ctx.strokeStyle = `rgba(110, 231, 183, ${alfa})`;
            ctx.beginPath();
            ctx.moveTo(a.x, a.y);
            ctx.lineTo(b.x, b.y);
            ctx.stroke();
          }
        }
      }

      // ligações do cursor (o "neurônio" ativo)
      if (mouse.ativo) {
        for (const n of nos) {
          const d = Math.hypot(n.x - mouse.x, n.y - mouse.y);
          if (d < RAIO_MOUSE) {
            ctx.strokeStyle = `rgba(167, 243, 208, ${(1 - d / RAIO_MOUSE) * 0.55})`;
            ctx.beginPath();
            ctx.moveTo(mouse.x, mouse.y);
            ctx.lineTo(n.x, n.y);
            ctx.stroke();
          }
        }
        const brilho = ctx.createRadialGradient(mouse.x, mouse.y, 0, mouse.x, mouse.y, 60);
        brilho.addColorStop(0, "rgba(110, 231, 183, 0.18)");
        brilho.addColorStop(1, "rgba(110, 231, 183, 0)");
        ctx.fillStyle = brilho;
        ctx.beginPath();
        ctx.arc(mouse.x, mouse.y, 60, 0, Math.PI * 2);
        ctx.fill();
      }

      // nós por cima das linhas
      for (const n of nos) {
        const pulso = 0.75 + 0.25 * Math.sin(t / 900 + n.fase);
        const perto = mouse.ativo && Math.hypot(n.x - mouse.x, n.y - mouse.y) < RAIO_MOUSE;
        ctx.save();
        ctx.translate(n.x, n.y);
        ctx.globalAlpha = (n.forma === "ponto" ? 0.85 : 0.6) * pulso + (perto ? 0.3 : 0);
        if (n.forma === "ponto") {
          ctx.fillStyle = n.cor;
          ctx.beginPath();
          ctx.arc(0, 0, n.tam * (perto ? 1.5 : 1), 0, Math.PI * 2);
          ctx.fill();
        } else {
          ctx.rotate(n.giro);
          ctx.strokeStyle = n.cor;
          ctx.lineWidth = 1.4;
          ctx.lineCap = "round";
          ctx.lineJoin = "round";
          const s = n.tam * (perto ? 1.15 : 1);
          if (n.forma === "casa") desenharCasa(ctx, s);
          else desenharChave(ctx, s);
        }
        ctx.restore();
      }

      if (!reduzir) raf = requestAnimationFrame(passo);
    };

    const mover = (e: PointerEvent) => {
      const r = canvas.getBoundingClientRect();
      mouse.x = e.clientX - r.left;
      mouse.y = e.clientY - r.top;
      mouse.ativo = true;
    };
    const sair = () => { mouse.ativo = false; };
    const visibilidade = () => {
      cancelAnimationFrame(raf);
      if (!document.hidden && !reduzir) raf = requestAnimationFrame(passo);
    };

    const ro = new ResizeObserver(() => {
      redimensionar();
      if (reduzir) passo(0);
    });
    ro.observe(pai);
    redimensionar();
    pai.addEventListener("pointermove", mover);
    pai.addEventListener("pointerleave", sair);
    document.addEventListener("visibilitychange", visibilidade);
    raf = requestAnimationFrame(passo);

    return () => {
      cancelAnimationFrame(raf);
      ro.disconnect();
      pai.removeEventListener("pointermove", mover);
      pai.removeEventListener("pointerleave", sair);
      document.removeEventListener("visibilitychange", visibilidade);
    };
  }, []);

  return <canvas ref={canvasRef} aria-hidden="true" className="pointer-events-none absolute inset-0" />;
}
