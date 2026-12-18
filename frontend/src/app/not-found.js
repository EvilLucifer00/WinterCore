import Link from "next/link";
import { Button } from "@/components/ui/button";
import { Navbar } from "@/components/common/Navbar";

export default function NotFound() {
  return (
    <div className="min-h-screen text-fg">
      <Navbar />
      <main className="mx-auto flex max-w-xl flex-col items-center justify-center px-4 py-24 text-center">
        <span className="font-mono text-sm font-semibold text-fg-secondary">404</span>
        <h1 className="mt-2 font-display text-3xl font-bold">
          Command route not found
        </h1>
        <p className="mt-2 text-sm text-fg-secondary">
          The requested event or simulation route does not exist.
        </p>
        <div className="mt-6 flex gap-3">
          <Link href="/">
            <Button variant="secondary">Go Home</Button>
          </Link>
          <Link href="/events/evt_001/simulate">
            <Button>Open Demo Command Center</Button>
          </Link>
        </div>
      </main>
    </div>
  );
}
