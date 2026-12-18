import { Inter, JetBrains_Mono, Kalnia } from "next/font/google";
import "./globals.css";
import { Providers } from "./providers";
import { FrostParticles } from "@/components/common/FrostParticles";
import { SnowCursor } from "@/components/common/SnowCursor";

const inter = Inter({
  variable: "--font-inter",
  subsets: ["latin"],
});

const kalnia = Kalnia({
  variable: "--font-kalnia",
  subsets: ["latin"],
  weight: ["400", "500", "600", "700"],
});

const jetbrainsMono = JetBrains_Mono({
  variable: "--font-jetbrains-mono",
  subsets: ["latin"],
});

export const metadata = {
  title: "WinterCore — Event Resilience Command Center",
  description:
    "Simulate event failures, discover hidden dependencies and validate AI-powered contingency plans before your winter celebration begins.",
};

export default function RootLayout({ children }) {
  return (
    <html
      lang="en"
      className={`${inter.variable} ${kalnia.variable} ${jetbrainsMono.variable} dark`}
    >
      <head>
        <meta name="color-scheme" content="dark" />
      </head>
      <body className="min-h-screen bg-main text-fg antialiased selection:bg-accent/30 selection:text-fg">
        <FrostParticles />
        <SnowCursor />
        <div className="relative z-10">
          <Providers>{children}</Providers>
        </div>
      </body>
    </html>
  );
}
