import type { Metadata } from "next";
import { Cormorant_Garamond, Inter, JetBrains_Mono } from "next/font/google";
import "./globals.css";
import { Navbar } from "@/components/Navbar";

const cormorant = Cormorant_Garamond({
  subsets: ["latin"],
  weight: ["500", "600", "700"],
  variable: "--font-serif",
  display: "swap",
});

const inter = Inter({
  subsets: ["latin"],
  variable: "--font-sans",
  display: "swap",
});

const jetbrains = JetBrains_Mono({
  subsets: ["latin"],
  variable: "--font-mono",
  display: "swap",
});

export const metadata: Metadata = {
  title: "NyayaAI — Premier Verified-Citation Indian Legal Intelligence",
  description:
    "High-precision multi-agent Indian legal assistant with verified citations, BNS/BNSS/BSA 2023 Knowledge Graph, DOCX/PDF drafting studio, and multilingual support (English, Hindi, Telugu).",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html
      lang="en"
      className={`dark ${cormorant.variable} ${inter.variable} ${jetbrains.variable}`}
      suppressHydrationWarning
    >
      <body className="min-h-screen font-sans antialiased bg-[#fbf8f1] text-[#111318] dark:bg-[#06080e] dark:text-[#f5f2ea] flex flex-col selection:bg-gold-500/30 selection:text-gold-200">
        <Navbar />
        <main className="flex-1 relative">{children}</main>
      </body>
    </html>
  );
}
