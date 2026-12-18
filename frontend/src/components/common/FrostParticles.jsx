"use client";

import { useEffect, useRef } from "react";

/**
 * Full-viewport subtle frost/snow particle canvas drifting softly behind the UI.
 * Reads --text-primary and --text-secondary from globals.css so it follows theme edits.
 */
export function FrostParticles() {
  const canvasRef = useRef(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const prefersReduced =
      typeof window !== "undefined" &&
      window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;

    let width = window.innerWidth;
    let height = window.innerHeight;
    let dpr = Math.min(window.devicePixelRatio || 1, 2);

    const readPalette = () => {
      const styles = getComputedStyle(document.documentElement);
      const warm = styles.getPropertyValue("--text-primary").trim() || "#e5dcc6";
      const cool = styles.getPropertyValue("--text-secondary").trim() || "#98a8be";
      return { warm, cool };
    };

    const hexToRgb = (hex) => {
      const clean = hex.replace("#", "");
      if (clean.length !== 6) return "185, 198, 216";
      const n = parseInt(clean, 16);
      return `${(n >> 16) & 255}, ${(n >> 8) & 255}, ${n & 255}`;
    };

    let palette = readPalette();
    let warmRgb = hexToRgb(palette.warm);
    let coolRgb = hexToRgb(palette.cool);

    const count = Math.min(95, Math.max(42, Math.floor((width * height) / 18000)));
    const particles = Array.from({ length: count }, (_, i) => {
      const isWarm = i % 4 === 0;
      const depth = 0.35 + ((i * 37) % 100) / 100 * 0.65;
      return {
        x: Math.random() * width,
        y: Math.random() * height,
        r: 0.7 + depth * 1.9,
        vx: (Math.random() - 0.5) * 0.18 * depth,
        vy: (0.14 + Math.random() * 0.34) * depth,
        phase: Math.random() * Math.PI * 2,
        swayAmp: 0.18 + Math.random() * 0.38,
        swaySpeed: 0.004 + Math.random() * 0.007,
        alpha: 0.1 + depth * 0.28,
        twinklePhase: Math.random() * Math.PI * 2,
        twinkleSpeed: 0.01 + Math.random() * 0.018,
        isWarm,
      };
    });

    const resize = () => {
      width = window.innerWidth;
      height = window.innerHeight;
      dpr = Math.min(window.devicePixelRatio || 1, 2);
      canvas.width = Math.floor(width * dpr);
      canvas.height = Math.floor(height * dpr);
      canvas.style.width = `${width}px`;
      canvas.style.height = `${height}px`;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    };

    resize();

    const drawFrame = (animate) => {
      ctx.clearRect(0, 0, width, height);

      for (const p of particles) {
        if (animate) {
          p.phase += p.swaySpeed;
          p.twinklePhase += p.twinkleSpeed;
          p.x += p.vx + Math.sin(p.phase) * p.swayAmp;
          p.y += p.vy;

          if (p.y > height + 8) {
            p.y = -8;
            p.x = Math.random() * width;
          }
          if (p.x > width + 8) p.x = -8;
          else if (p.x < -8) p.x = width + 8;
        }

        const twinkle = 0.72 + Math.sin(p.twinklePhase) * 0.28;
        const a = p.alpha * twinkle;
        const rgb = p.isWarm ? warmRgb : coolRgb;

        // Soft circular frost mote (zero hard box edges)
        const grad = ctx.createRadialGradient(p.x, p.y, 0, p.x, p.y, p.r * 2.6);
        grad.addColorStop(0, `rgba(${rgb}, ${a.toFixed(3)})`);
        grad.addColorStop(0.45, `rgba(${rgb}, ${(a * 0.4).toFixed(3)})`);
        grad.addColorStop(1, `rgba(${rgb}, 0)`);

        ctx.fillStyle = grad;
        ctx.beginPath();
        ctx.arc(p.x, p.y, p.r * 2.6, 0, Math.PI * 2);
        ctx.fill();
      }
    };

    let rafId = 0;
    const loop = () => {
      drawFrame(true);
      rafId = requestAnimationFrame(loop);
    };

    if (prefersReduced) {
      drawFrame(false);
    } else {
      loop();
    }

    window.addEventListener("resize", resize);
    return () => {
      cancelAnimationFrame(rafId);
      window.removeEventListener("resize", resize);
    };
  }, []);

  return (
    <canvas
      ref={canvasRef}
      aria-hidden="true"
      className="no-print pointer-events-none fixed inset-0 z-0"
    />
  );
}
