import Link from "next/link";
import { Snowflake } from "lucide-react";

export function Logo({ href = "/", compact = false }) {
  return (
    <Link
      href={href}
      className="inline-flex items-center gap-2.5 text-fg focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent rounded-lg"
    >
      <span className="flex h-8 w-8 items-center justify-center rounded-lg border border-sky-400/40 bg-sky-500/15 text-fg-secondary">
        <Snowflake className="h-4 w-4" />
      </span>
      {!compact ? (
        <span className="font-display text-lg font-bold tracking-tight">
          Winter<span className="text-accent">Core</span>
        </span>
      ) : null}
    </Link>
  );
}
