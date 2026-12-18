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
    </div>
  );
}
