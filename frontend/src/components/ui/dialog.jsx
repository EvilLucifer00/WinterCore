"use client";

import { useEffect, useId, useRef } from "react";
import { X } from "lucide-react";
import { cn } from "@/lib/utils";

export function Dialog({ open, onClose, title, description, children, className }) {
  const dialogRef = useRef(null);
  const titleId = useId();

  useEffect(() => {
    const el = dialogRef.current;
    if (!el) return;
    if (open && !el.open) {
      el.showModal();
    } else if (!open && el.open) {
      el.close();
    }
  }, [open]);

  if (!open) return null;

  return (
    <dialog
      ref={dialogRef}
      aria-labelledby={titleId}
      onCancel={(e) => {
        e.preventDefault();
        onClose?.();
      }}
      onPointerDown={(e) => {
        const rect = dialogRef.current?.getBoundingClientRect();
        if (!rect) return;
        const outside =
          e.clientX < rect.left ||
          e.clientX > rect.right ||
          e.clientY < rect.top ||
          e.clientY > rect.bottom;
        if (outside) onClose?.();
      }}
      className={cn(
        "m-auto w-[min(92vw,560px)] rounded-2xl border border-border-main bg-card p-0 text-fg shadow-2xl",
        className
      )}
    >
      <div className="flex items-start justify-between gap-4 border-b border-border-main px-5 py-4">
        <div>
          <h1 id={titleId} className="text-base font-semibold text-fg">
            {title}
          </h1>
          {description ? (
            <p className="mt-1 text-xs text-fg-secondary">{description}</p>
          ) : null}
        </div>
        <button
          type="button"
          onClick={onClose}
          aria-label="Close dialog"
          className="rounded-lg p-1.5 text-fg-secondary hover:bg-surface hover:text-fg focus-visible:outline-2 focus-visible:outline-accent cursor-pointer"
        >
          <X className="h-4 w-4" />
        </button>
      </div>
      <div className="p-5">{children}</div>
    </dialog>
  );
}
