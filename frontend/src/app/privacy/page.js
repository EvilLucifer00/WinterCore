import Link from "next/link";
import { Navbar } from "@/components/common/Navbar";

export const metadata = {
  title: "Privacy Policy — WinterCore",
};

export default function PrivacyPage() {
  return (
    <div className="min-h-screen text-fg">
      <Navbar />
      <main className="mx-auto max-w-3xl space-y-6 px-6 py-16 text-sm leading-relaxed text-fg-secondary">
        <h1 className="text-3xl font-semibold text-fg">Privacy Policy</h1>
        <p className="text-xs text-fg-muted">
          Draft template — replace contact details and have legal counsel review before launching to real users.
        </p>
        <section className="space-y-2">
          <h2 className="text-base font-semibold text-fg">What We Collect</h2>
          <p>
            WinterCore processes event configuration data you enter (event names, schedules, capacities, budgets, arrangements, and backup resources) solely to generate dependency graphs, failure simulations, and recovery recommendations.
          </p>
        </section>
        <section className="space-y-2">
          <h2 className="text-base font-semibold text-fg">Sharing & Retention</h2>
          <p>
            Event data is not sold or shared with advertising trackers. In development mode, records are held temporarily in memory and reset on server restart. When deployed with persistent storage, data is retained only as long as needed for your simulation history.
          </p>
        </section>
        <section className="space-y-2">
          <h2 className="text-base font-semibold text-fg">Contact & Deletion</h2>
          <p>
            To report a privacy or security concern or request data removal, contact{" "}
            <a href="mailto:security@example.com" className="text-fg underline">
              security@example.com
            </a>{" "}
            (update this address before launch).
          </p>
        </section>
        <Link href="/" className="inline-block text-xs text-fg underline">
          Back to home
        </Link>
      </main>
    </div>
  );
}
