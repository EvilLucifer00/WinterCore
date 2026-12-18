"use client";

import { useEffect, useRef } from "react";

/**
 * Draws a crisp, tiny 6-pointed crystalline snowflake centered at (0, 0).
 */
function drawMiniSnowflake(ctx, radius, color, alpha) {
  ctx.save();
  ctx.globalAlpha = alpha;
  ctx.strokeStyle = color;
  ctx.lineWidth = Math.max(0.75, radius * 0.16);
  ctx.lineCap = "round";

  for (let i = 0; i < 6; i++) {
    ctx.rotate(Math.PI / 3);
    ctx.beginPath();
    ctx.moveTo(0, 0);
    ctx.lineTo(0, -radius);
    ctx.moveTo(0, -radius * 0.56);
    ctx.lineTo(-radius * 0.24, -radius * 0.78);
    ctx.moveTo(0, -radius * 0.56);
    ctx.lineTo(radius * 0.24, -radius * 0.78);
    ctx.stroke();
  }
  ctx.restore();
}

const CORNER_GLOWS = [
  {
    id: "top-left",
    position: "-left-[340px] -top-[310px]",
    background:
      "radial-gradient(ellipse 70% 66% at 50% 50%, rgba(245,250,255,0.18) 0%, rgba(212,234,255,0.09) 30%, rgba(168,208,255,0.028) 55%, rgba(255,255,255,0) 74%)",
  },
  {
    id: "top-right",
    position: "-right-[340px] -top-[310px]",
    background:
      "radial-gradient(ellipse 66% 70% at 50% 50%, rgba(226,242,255,0.16) 0%, rgba(182,216,255,0.08) 32%, rgba(145,192,248,0.024) 56%, rgba(255,255,255,0) 74%)",
  },
  {
    id: "bottom-left",
    position: "-bottom-[340px] -left-[340px]",
    background:
      "radial-gradient(ellipse 66% 70% at 50% 50%, rgba(246,240,224,0.14) 0%, rgba(214,232,255,0.07) 32%, rgba(165,204,255,0.022) 56%, rgba(255,255,255,0) 74%)",
  },
  {
    id: "bottom-right",
    position: "-bottom-[340px] -right-[340px]",
    background:
      "radial-gradient(ellipse 70% 66% at 50% 50%, rgba(238,247,255,0.17) 0%, rgba(196,226,255,0.085) 30%, rgba(155,198,250,0.025) 55%, rgba(255,255,255,0) 74%)",
  },
];

const CORNER_MASK =
  "radial-gradient(circle, black 28%, rgba(0,0,0,0.45) 56%, transparent 88%)";

/**
 * Global winter atmosphere overlay:
 * - Four soft, dynamically distorted frost mist glows anchored to the viewport
 *   corners at z-0 behind all UI components
 * - On click (pointer devices), bubbles up soft frost motes & delicate mini
 *   snowflakes matching FrostParticles
 * Respects prefers-reduced-motion.
 */
export function SnowCursor() {
  const turbRef = useRef(null);
  const dispRef = useRef(null);
  const cornerRefs = useRef([]);
  const canvasRef = useRef(null);

  useEffect(() => {
    if (typeof window === "undefined") return;
    const isFinePointer = window.matchMedia?.("(pointer: fine)").matches;
    const prefersReduced = window.matchMedia?.(
      "(prefers-reduced-motion: reduce)"
    ).matches;
    if (prefersReduced) return;

    const turb = turbRef.current;
    const disp = dispRef.current;
    const canvas = canvasRef.current;
    const ctx = canvas ? canvas.getContext("2d") : null;

    let width = window.innerWidth;
    let height = window.innerHeight;
    let dpr = Math.min(window.devicePixelRatio || 1, 2);

    const resize = () => {
      if (!canvas || !ctx) return;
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

    let frameCount = 0;
    let prevTime = performance.now();
    let elapsed = 0;
    let rafId = 0;
    const particles = [];

    const spawnBurst = (x, y) => {
      // Soft glowing bubble-up frost motes echoing FrostParticles
      const moteCount = 9;
      for (let i = 0; i < moteCount; i++) {
        const angle = -Math.PI / 2 + (Math.random() - 0.5) * 1.45;
        const speed = 0.55 + Math.random() * 1.15;
        const depth = 0.45 + Math.random() * 0.65;
        particles.push({
          kind: "mote",
          x: x + (Math.random() - 0.5) * 12,
          y: y + (Math.random() - 0.5) * 8,
          vx: Math.cos(angle) * speed * 0.55,
          vy: -0.65 - Math.random() * 1.25 * depth,
          r: 1.4 + depth * 2.4,
          life: 0,
          maxLife: 48 + Math.random() * 34,
          swayPhase: Math.random() * Math.PI * 2,
          swaySpeed: 0.09 + Math.random() * 0.07,
          swayAmp: 0.35 + Math.random() * 0.65,
          alpha: 0.42 + depth * 0.35,
          rgb: i % 4 === 0 ? "245, 240, 224" : "228, 242, 255",
        });
      }

      // Delicate rotating crystal flakes rising gently from the click
      const flakeCount = 4;
      for (let i = 0; i < flakeCount; i++) {
        const spread = (i - (flakeCount - 1) / 2) * 11 + (Math.random() - 0.5) * 6;
        particles.push({
          kind: "flake",
          x: x + spread * 0.4,
          y: y + (Math.random() - 0.5) * 6,
          vx: spread * 0.045 + (Math.random() - 0.5) * 0.35,
          vy: -0.9 - Math.random() * 1.1,
          r: 4.2 + Math.random() * 3.6,
          rot: Math.random() * Math.PI,
          vRot: (Math.random() - 0.5) * 0.065,
          life: 0,
          maxLife: 56 + Math.random() * 28,
          swayPhase: Math.random() * Math.PI * 2,
          swaySpeed: 0.075 + Math.random() * 0.05,
          swayAmp: 0.45 + Math.random() * 0.6,
          alpha: 0.62 + Math.random() * 0.25,
          color: i % 2 === 0 ? "#f2f8ff" : "#cfe6ff",
        });
      }
    };

    const tick = (now = performance.now()) => {
      const dt = Math.min((now - prevTime) / 1000, 0.05);
      prevTime = now;
      elapsed += dt;
      frameCount += 1;

      // Gently breathe & morph the four corner frost mist glows
      cornerRefs.current.forEach((el, idx) => {
        if (!el) return;
        const phase = elapsed * 0.42 + idx * 1.57;
        const s = 1 + Math.sin(phase) * 0.08;
        const rot = Math.sin(phase * 0.72) * 14 + idx * 9;
        el.style.transform = `rotate(${rot.toFixed(2)}deg) scale(${s.toFixed(3)})`;
      });

      // Throttle SVG filter attribute updates (~30fps) for smooth organic ripples
      if (frameCount % 2 === 0 && turb && disp) {
        const fx = 0.009 + Math.sin(elapsed * 0.48) * 0.0028;
        const fy = 0.013 + Math.cos(elapsed * 0.36) * 0.0032;
        const scale = 48 + Math.sin(elapsed * 0.62) * 18;
        turb.setAttribute("baseFrequency", `${fx.toFixed(4)} ${fy.toFixed(4)}`);
        disp.setAttribute("scale", scale.toFixed(1));
      }

      // Update & render click frost bubbles
      if (ctx) {
        ctx.clearRect(0, 0, width, height);
        for (let i = particles.length - 1; i >= 0; i--) {
          const p = particles[i];
          p.life += 1;
          if (p.life >= p.maxLife) {
            particles.splice(i, 1);
            continue;
          }

          const t = p.life / p.maxLife;
          const fade = t < 0.15 ? t / 0.15 : Math.pow(1 - (t - 0.15) / 0.85, 1.45);
          p.swayPhase += p.swaySpeed;
          p.x += p.vx + Math.sin(p.swayPhase) * p.swayAmp;
          p.y += p.vy;
          p.vy *= 0.985;
          p.vx *= 0.98;

          const a = p.alpha * fade;
          if (p.kind === "mote") {
            const glowR = p.r * 2.5;
            const grad = ctx.createRadialGradient(p.x, p.y, 0, p.x, p.y, glowR);
            grad.addColorStop(0, `rgba(${p.rgb}, ${a.toFixed(3)})`);
            grad.addColorStop(0.42, `rgba(${p.rgb}, ${(a * 0.42).toFixed(3)})`);
            grad.addColorStop(1, `rgba(${p.rgb}, 0)`);
            ctx.fillStyle = grad;
            ctx.beginPath();
            ctx.arc(p.x, p.y, glowR, 0, Math.PI * 2);
            ctx.fill();
          } else {
            p.rot += p.vRot;
            ctx.save();
            ctx.translate(p.x, p.y);
            ctx.rotate(p.rot);
            drawMiniSnowflake(ctx, p.r * (0.78 + t * 0.35), p.color, a);
            ctx.restore();
          }
        }
      }

      rafId = requestAnimationFrame(tick);
    };

    const onPointerDown = (e) => {
      if (!isFinePointer || e.pointerType === "touch") return;
      spawnBurst(e.clientX, e.clientY);
    };

    window.addEventListener("resize", resize);
    window.addEventListener("pointerdown", onPointerDown, { passive: true });
    rafId = requestAnimationFrame(tick);

    return () => {
      cancelAnimationFrame(rafId);
      window.removeEventListener("resize", resize);
      window.removeEventListener("pointerdown", onPointerDown);
    };
  }, []);

  return (
    <>
      <svg aria-hidden="true" className="no-print pointer-events-none fixed h-0 w-0">
        <defs>
          <filter
            id="snow-corner-diffusion"
            x="-50%"
            y="-50%"
            width="200%"
            height="200%"
          >
            <feTurbulence
              ref={turbRef}
              type="fractalNoise"
              baseFrequency="0.009 0.013"
              numOctaves="3"
              seed="11"
              result="noise"
            />
            <feDisplacementMap
              ref={dispRef}
              in="SourceGraphic"
              in2="noise"
              scale="48"
              xChannelSelector="R"
              yChannelSelector="G"
              result="warped"
            />
            <feGaussianBlur in="warped" stdDeviation="54" />
          </filter>
        </defs>
      </svg>

      {/* Four soft distorted frost glows anchored behind all UI components */}
      <div
        aria-hidden="true"
        className="no-print pointer-events-none fixed inset-0 z-0 overflow-hidden"
      >
        {CORNER_GLOWS.map((corner, idx) => (
          <div
            key={corner.id}
            className={`absolute ${corner.position} h-[680px] w-[680px]`}
            style={{
              maskImage: CORNER_MASK,
              WebkitMaskImage: CORNER_MASK,
            }}
          >
            <div
              ref={(el) => {
                cornerRefs.current[idx] = el;
              }}
              className="absolute inset-16 rounded-full will-change-transform"
              style={{
                filter: "url(#snow-corner-diffusion)",
                background: corner.background,
              }}
            />
          </div>
        ))}
      </div>

      {/* Click frost & snowflake bubble-up canvas */}
      <canvas
        ref={canvasRef}
        aria-hidden="true"
        className="no-print pointer-events-none fixed inset-0 z-50"
      />
    </>
  );
}
