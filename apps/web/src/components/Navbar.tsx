"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import { Moon, Sun, ShieldAlert } from "lucide-react";
import { AnimatedScalesLogo } from "@/components/LegalUI";

const NAV_LINKS = [
  { href: "/", label: "Chambers" },
  { href: "/chat", label: "Counsel" },
  { href: "/suite", label: "Legal Suite" },
  { href: "/frontier", label: "Frontier AI" },
  { href: "/converter", label: "Converter" },
  { href: "/drafting", label: "Drafting" },
  { href: "/matters", label: "Matters" },
  { href: "/admin", label: "MLOps" },
];

export function Navbar() {
  const pathname = usePathname();
  const [dark, setDark] = useState(true);

  useEffect(() => {
    const saved = window.localStorage.getItem("nyayaai_theme");
    const isDark = saved ? saved === "dark" : true;
    setDark(isDark);
    document.documentElement.classList.toggle("dark", isDark);
  }, []);

  function toggleTheme() {
    const next = !dark;
    setDark(next);
    document.documentElement.classList.toggle("dark", next);
    window.localStorage.setItem("nyayaai_theme", next ? "dark" : "light");
  }

  return (
    <header className="sticky top-0 z-50 border-b border-gold-500/20 bg-[#fbf8f1]/85 dark:bg-[#06080e]/85 backdrop-blur-xl">
      {/* Subtle gold disclaimer ribbon */}
      <div className="bg-gradient-to-r from-gold-900/10 via-gold-500/15 to-gold-900/10 dark:from-gold-950/60 dark:via-gold-900/30 dark:to-gold-950/60 border-b border-gold-500/20 px-4 py-1.5 text-center text-[11px] text-gold-900 dark:text-gold-200/90 flex items-center justify-center gap-2 tracking-wide">
        <ShieldAlert className="h-3.5 w-3.5 shrink-0 text-gold-500" />
        <span>
          <strong className="font-semibold">Informational Research Only — Not Formal Legal Advice.</strong>{" "}
          Every statute &amp; judgment citation is verified against NyayaAI&apos;s Indian law corpus.
        </span>
      </div>

      <div className="max-w-7xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between gap-4">
        <Link href="/" className="flex items-center gap-2.5 group">
          <div className="p-1 rounded-xl bg-gradient-to-br from-gold-500/20 to-gold-700/10 border border-gold-500/35 shadow-inner">
            <AnimatedScalesLogo size={30} />
          </div>
          <div className="leading-none">
            <span className="font-serif font-bold text-2xl tracking-tight text-slate-900 dark:text-[#f8f4ea]">
              Nyaya<span className="text-gold-gradient">AI</span>
            </span>
            <span className="block text-[9px] uppercase tracking-[0.26em] text-gold-600 dark:text-gold-400/80 font-semibold mt-0.5">
              Indian Jurisprudence
            </span>
          </div>
        </Link>

        {/* Animated sliding-pill navigation */}
        <nav className="flex items-center gap-1 overflow-x-auto py-1">
          {NAV_LINKS.map((item) => {
            const active = pathname === item.href;
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`relative px-3.5 py-1.5 rounded-lg text-xs sm:text-sm font-medium whitespace-nowrap transition-colors ${
                  active
                    ? "text-[#0b0d12] font-semibold"
                    : "text-slate-600 dark:text-slate-300 hover:text-gold-600 dark:hover:text-gold-300"
                }`}
              >
                {active && (
                  <motion.span
                    layoutId="nav-active-pill"
                    transition={{ type: "spring", stiffness: 380, damping: 30 }}
                    className="absolute inset-0 rounded-lg bg-gradient-to-r from-[#d49b2a] via-[#f0cd76] to-[#c4871d] shadow-[0_4px_18px_-4px_rgba(223,170,56,0.65)]"
                  />
                )}
                <span className="relative z-10">{item.label}</span>
              </Link>
            );
          })}
        </nav>

        <motion.button
          whileHover={{ scale: 1.08, rotate: 12 }}
          whileTap={{ scale: 0.92 }}
          onClick={toggleTheme}
          aria-label="Toggle dark or light mode"
          className="p-2.5 rounded-xl judicial-glass hover:border-gold-400/60 transition"
        >
          {dark ? (
            <Sun className="h-4 w-4 text-gold-300" />
          ) : (
            <Moon className="h-4 w-4 text-gold-700" />
          )}
        </motion.button>
      </div>
    </header>
  );
}
