import { cn } from "@/lib/utils";

const VARIANTS = {
  primary:
    "bg-accent text-main hover:bg-accent-hover font-semibold",
  secondary:
    "bg-card text-fg border border-border-main hover:border-accent/60 hover:bg-elevated",
  ai: "bg-accent-ai text-main hover:bg-violet-300 font-semibold",
  danger:
    "bg-red-500/15 text-red-300 border border-red-500/40 hover:bg-red-500/25",
  ghost:
    "bg-transparent text-fg-secondary hover:text-fg hover:bg-card",
};

const SIZES = {
  sm: "h-8 px-3 text-xs rounded-md gap-1.5",
  md: "h-10 px-4 text-sm rounded-lg gap-2",
  lg: "h-11 px-6 text-sm rounded-lg gap-2",
};

export function Button({
  children,
  variant = "primary",
  size = "md",
  className,
  type = "button",
  disabled = false,
  ...props
}) {
  return (
    <button
      type={type}
      disabled={disabled}
      className={cn(
        "inline-flex items-center justify-center whitespace-nowrap font-medium transition-[background-color,border-color,color,transform] duration-150 ease-out active:scale-[0.98] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent disabled:pointer-events-none disabled:opacity-45 cursor-pointer",
        VARIANTS[variant] || VARIANTS.primary,
        SIZES[size] || SIZES.md,
        className
      )}
      {...props}
    >
      {children}
    </button>
  );
}
