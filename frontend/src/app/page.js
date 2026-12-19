import Link from "next/link";
import { Navbar } from "@/components/common/Navbar";
import { HeroSection } from "@/features/landing/HeroSection";
import { DemoPreview } from "@/features/landing/DemoPreview";
import { FeatureSection } from "@/features/landing/FeatureSection";
import { WorkflowSection } from "@/features/landing/WorkflowSection";

export default function LandingPage() {
  return (
    <div className="min-h-screen text-fg">
      <Navbar />
      <main>
        <HeroSection />
        <DemoPreview />
        <FeatureSection />
        <WorkflowSection />
      </main>
      <footer className="border-t border-border-main px-6 py-8 text-xs text-fg-secondary">
        <div className="mx-auto flex max-w-6xl flex-col items-center justify-between gap-4 sm:flex-row">
          <p>WinterCore / SeasonForge — Event Resilience Simulator</p>
          <div className="flex flex-wrap items-center gap-5">
            <Link href="/privacy" className="hover:text-fg transition-colors">
              Privacy Policy
            </Link>
            <Link href="/terms" className="hover:text-fg transition-colors">
              Terms of Use
            </Link>
            <a
              href="mailto:security@example.com"
              className="hover:text-fg transition-colors"
            >
              Contact / Security
            </a>
          </div>
        </div>
      </footer>
    </div>
  );
}
