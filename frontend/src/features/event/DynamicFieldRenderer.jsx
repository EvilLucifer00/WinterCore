"use client";

import { useId } from "react";
import { Input, Select } from "@/components/ui/input";

export function DynamicFieldRenderer({ field, value, error, onChange }) {
  const inputId = useId();
  const errorId = `${inputId}-err`;

  const handleNumberChange = (e) => {
    const raw = e.target.value;
    onChange(field.name, raw === "" ? "" : Number(raw));
  };

  return (
    <div className="flex flex-col gap-1.5">
      {field.type !== "boolean" ? (
        <label htmlFor={inputId} className="text-xs font-medium text-fg">
          {field.label}
          {field.required ? <span className="ml-1 text-red-400" aria-hidden="true">*</span> : null}
          {field.type === "currency" ? (
            <span className="ml-1.5 font-mono text-[11px] text-fg-secondary">(INR)</span>
          ) : null}
        </label>
      ) : null}

      {field.type === "number" || field.type === "currency" ? (
        <Input
          id={inputId}
          type="number"
          min={field.min ?? 0}
          max={field.max}
          value={value ?? ""}
          aria-invalid={Boolean(error)}
          aria-describedby={error ? errorId : undefined}
          onChange={handleNumberChange}
        />
      ) : field.type === "text" ? (
        <Input
          id={inputId}
          type="text"
          value={value ?? ""}
          aria-invalid={Boolean(error)}
          aria-describedby={error ? errorId : undefined}
          onChange={(e) => onChange(field.name, e.target.value)}
        />
      ) : field.type === "select" ? (
        <Select
          id={inputId}
          value={value ?? ""}
          aria-invalid={Boolean(error)}
          aria-describedby={error ? errorId : undefined}
          onChange={(e) => onChange(field.name, e.target.value)}
        >
          {(field.options || []).map((opt) => (
            <option key={opt.value ?? opt} value={opt.value ?? opt}>
              {opt.label ?? opt}
            </option>
          ))}
        </Select>
      ) : field.type === "boolean" ? (
        <label className="inline-flex items-center gap-2.5 text-sm text-fg cursor-pointer py-1">
          <input
            id={inputId}
            type="checkbox"
            checked={Boolean(value)}
            onChange={(e) => onChange(field.name, e.target.checked)}
            className="h-4 w-4 rounded border-border-main bg-surface accent-accent"
          />
          <span>{field.label}</span>
        </label>
      ) : null}

      {error ? (
        <p id={errorId} role="alert" className="text-xs text-red-400">
          {error}
        </p>
      ) : null}
    </div>
  );
}
