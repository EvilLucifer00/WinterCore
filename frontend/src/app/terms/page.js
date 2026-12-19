import Link from "next/link";
import { Navbar } from "@/components/common/Navbar";

export const metadata = {
  title: "Terms of Use — WinterCore",
};

export default function TermsPage() {
  return (
    <div className="min-h-screen text-fg">
      <Navbar />
      <main className="mx-auto max-w-3xl space-y-6 px-6 py-16 text-sm leading-relaxed text-fg-secondary">
        <h1 className="text-3xl font-semibold text-fg">Terms of Use</h1>
        <p className="text-xs text-fg-muted">
          Draft template — replace contact details and have legal counsel review before launching to real users.
        </p>
        <section className="space-y-2">
          <h2 className="text-base font-semibold text-fg">Planning & Simulation Only</h2>
          <p>
            WinterCore provides scenario modeling and recovery suggestions for planning purposes. Always verify safety, structural, regulatory, and vendor requirements with qualified professionals before any live event.
          </p>
        </section>
        <section className="space-y-2">
          <h2 className="text-base font-semibold text-fg">Acceptable Use</h2>
          <p>
            Do not abuse the API with automated flooding, submit malicious payloads, or upload sensitive personal data without appropriate authorization and parental consent where required (e.g., users under 18 under India&apos;s DPDP Act).
          </p>
        </section>
        <section className="space-y-2">
          <h2 className="text-base font-semibold text-fg">Contact</h2>
          <p>
            Questions about these terms can be sent to{" "}
            <a href="mailto:security@example.com" className="text-fg underline">
              security@example.com
            </a>
            .
          </p>
        </section>
        <Link href="/" className="inline-block text-xs text-fg underline">
          Back to home
        </Link>
      </main>
    </div>
  );
}
