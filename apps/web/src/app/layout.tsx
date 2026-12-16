import type { Metadata } from "next";
import "./globals.css";
import { Navbar } from "@/components/Navbar";

export const metadata: Metadata = {
  title: "NyayaAI — Verified-Citation Multi-Agent Indian Legal Assistant",
  description:
    "Production-grade Indian law assistant with verified citations, BNS/BNSS/BSA 2023 Knowledge Graph, LangGraph specialist agents, DOCX/PDF drafting studio, and multilingual support (English, Hindi, Telugu).",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="dark" suppressHydrationWarning>
      <body className="min-h-screen antialiased bg-white text-slate-900 dark:bg-slate-950 dark:text-slate-50 flex flex-col">
        <Navbar />
        <main className="flex-1">{children}</main>
      </body>
    </html>
  );
}
