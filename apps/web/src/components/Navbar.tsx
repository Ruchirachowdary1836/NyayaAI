"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { Scale, Moon, Sun, ShieldAlert } from "lucide-react";

const NAV_LINKS = [
  { href: "/", label: "Home" },
  { href: "/chat", label: "Legal Assistant" },
  { href: "/converter", label: "Law Converter" },
  { href: "/drafting", label: "Drafting Studio" },
  { href: "/matters", label: "Saved Matters" },
  { href: "/admin", label: "MLOps Admin" },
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
    <header className="sticky top-0 z-40 border-b border-slate-200/80 dark:border-slate-800 bg-white/90 dark:bg-slate-950/90 backdrop-blur">
      <div className="bg-amber-50 dark:bg-amber-950/50 border-b border-amber-200 dark:border-amber-900/60 px-4 py-1.5 text-center text-xs text-amber-900 dark:text-amber-200 flex items-center justify-center gap-2">
        <ShieldAlert className="h-3.5 w-3.5 shrink-0" />
        <span>
          <strong>Informational Only — Not Legal Advice.</strong> NyayaAI verifies citations against Indian statutory &amp; case corpora; always consult a qualified advocate.
        </span>
      </div>
      <div className="max-w-7xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between gap-4">
        <Link href="/" className="flex items-center gap-2.5 font-bold text-lg tracking-tight">
          <span className="p-1.5 rounded-lg bg-amber-600 text-white">
            <Scale className="h-5 w-5" />
          </span>
          <span>NyayaAI</span>
          <span className="hidden sm:inline-block text-[11px] font-medium px-2 py-0.5 rounded-full bg-emerald-100 dark:bg-emerald-950 text-emerald-700 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-800">
            BNS 2023 Ready
          </span>
        </Link>

        <nav className="flex items-center gap-1 overflow-x-auto">
          {NAV_LINKS.map((item) => {
            const active = pathname === item.href;
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`px-3 py-1.5 rounded-lg text-sm font-medium whitespace-nowrap transition-colors ${
                  active
                    ? "bg-amber-600 text-white"
                    : "text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800"
                }`}
              >
                {item.label}
              </Link>
            );
          })}
        </nav>

        <button
          onClick={toggleTheme}
          aria-label="Toggle dark or light mode"
          className="p-2 rounded-lg border border-slate-200 dark:border-slate-800 hover:bg-slate-100 dark:hover:bg-slate-800"
        >
          {dark ? <Sun className="h-4 w-4 text-amber-400" /> : <Moon className="h-4 w-4 text-slate-700" />}
        </button>
      </div>
    </header>
  );
}
