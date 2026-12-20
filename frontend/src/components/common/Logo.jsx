import Link from "next/link";
import { Snowflake } from "lucide-react";

export function Logo({ href = "/", compact = false }) {
  return (
    <Link
      href={href}
      className="group inline-flex items-center gap-2.5 rounded-lg text-fg focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent"
    >
      <span className="flex h-8 w-8 items-center justify-center rounded-lg border border-border-main bg-card text-fg transition-[border-color,background-color,transform] duration-200 ease-out group-hover:border-accent group-hover:bg-elevated">
        <Snowflake className="h-4 w-4 transition-transform duration-300 ease-out group-hover:rotate-45" />
      </span>
      {!compact ? (
        <span className="font-display text-lg font-semibold tracking-[-0.02em] text-fg">
          Winter<span className="text-accent">Core</span>
        </span>
      ) : null}
    </Link>
  );
}
