"use client";

import React from "react";
import Link from "next/link";
import { motion } from "framer-motion";

/**
 * Custom animated SVG Scales of Justice emblem with gentle pendulum motion.
 */
export function AnimatedScalesLogo({ size = 34 }: { size?: number }) {
  return (
    <motion.svg
      width={size}
      height={size}
      viewBox="0 0 48 48"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      whileHover={{ scale: 1.08 }}
      transition={{ type: "spring", stiffness: 320, damping: 18 }}
      className="shrink-0"
    >
      <defs>
        <linearGradient id="nyayaGold" x1="0" y1="0" x2="48" y2="48" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="#f7e1a0" />
          <stop offset="50%" stopColor="#dfaa38" />
          <stop offset="100%" stopColor="#9c6414" />
        </linearGradient>
      </defs>
      {/* Pillar & Base */}
      <path d="M24 8V38" stroke="url(#nyayaGold)" strokeWidth="2.4" strokeLinecap="round" />
      <path d="M15 39H33" stroke="url(#nyayaGold)" strokeWidth="2.8" strokeLinecap="round" />
      <circle cx="24" cy="8" r="2.6" fill="url(#nyayaGold)" />

      {/* Gently balancing beam & pans */}
      <motion.g
        style={{ transformOrigin: "24px 13px" }}
        animate={{ rotate: [-2.4, 2.4, -2.4] }}
        transition={{ duration: 6, repeat: Infinity, ease: "easeInOut" }}
      >
        <path d="M10 13H38" stroke="url(#nyayaGold)" strokeWidth="2.2" strokeLinecap="round" />
        {/* Left Pan */}
        <path d="M12 13L8 25H16L12 13Z" stroke="url(#nyayaGold)" strokeWidth="1.5" strokeLinejoin="round" />
        <path d="M7 25C7 28 9.2 30 12 30C14.8 30 17 28 17 25H7Z" fill="url(#nyayaGold)" fillOpacity="0.88" />
        {/* Right Pan */}
        <path d="M36 13L32 25H40L36 13Z" stroke="url(#nyayaGold)" strokeWidth="1.5" strokeLinejoin="round" />
        <path d="M31 25C31 28 33.2 30 36 30C38.8 30 41 28 41 25H31Z" fill="url(#nyayaGold)" fillOpacity="0.88" />
      </motion.g>
    </motion.svg>
  );
}

interface ButtonProps {
  children: React.ReactNode;
  href?: string;
  onClick?: () => void;
  type?: "button" | "submit" | "reset";
  disabled?: boolean;
  className?: string;
  size?: "sm" | "md" | "lg";
}

/**
 * High-class Burnished Gold Button with animated metallic sheen sweep & tactile spring press.
 */
export function GoldButton({
  children,
  href,
  onClick,
  type = "button",
  disabled = false,
  className = "",
  size = "md",
}: ButtonProps) {
  const pad =
    size === "sm"
      ? "px-3.5 py-2 text-xs rounded-lg"
      : size === "lg"
      ? "px-7 py-3.5 text-sm sm:text-base rounded-xl"
      : "px-5 py-2.5 text-sm rounded-xl";

  const inner = (
    <motion.span
      whileHover={disabled ? undefined : { scale: 1.025, y: -1 }}
      whileTap={disabled ? undefined : { scale: 0.975 }}
      transition={{ type: "spring", stiffness: 420, damping: 24 }}
      className={`group relative overflow-hidden inline-flex items-center justify-center gap-2 font-semibold tracking-wide text-[#0b0d12] bg-gradient-to-r from-[#d49b2a] via-[#f1cf7a] to-[#c4871d] shadow-[0_6px_28px_-6px_rgba(223,170,56,0.55)] hover:shadow-[0_10px_34px_-4px_rgba(223,170,56,0.75)] border border-[#f8e3a8]/60 transition-shadow ${pad} ${
        disabled ? "opacity-45 cursor-not-allowed" : "cursor-pointer"
      } ${className}`}
    >
      {/* Animated gold light sweep */}
      <span
        aria-hidden="true"
        className="pointer-events-none absolute inset-y-0 -left-1/2 w-1/2 bg-gradient-to-r from-transparent via-white/45 to-transparent -skew-x-12 group-hover:animate-shimmer"
      />
      <span className="relative z-10 inline-flex items-center gap-2">{children}</span>
    </motion.span>
  );

  if (href) {
    return <Link href={href}>{inner}</Link>;
  }
  return (
    <button type={type} onClick={onClick} disabled={disabled} className="inline-flex">
      {inner}
    </button>
  );
}

/**
 * Secondary Obsidian / Ivory Glassmorphic Button with animated gold hairline glow.
 */
export function ObsidianButton({
  children,
  href,
  onClick,
  type = "button",
  disabled = false,
  className = "",
  size = "md",
}: ButtonProps) {
  const pad =
    size === "sm"
      ? "px-3.5 py-2 text-xs rounded-lg"
      : size === "lg"
      ? "px-7 py-3.5 text-sm sm:text-base rounded-xl"
      : "px-5 py-2.5 text-sm rounded-xl";

  const inner = (
    <motion.span
      whileHover={disabled ? undefined : { scale: 1.02, y: -1 }}
      whileTap={disabled ? undefined : { scale: 0.98 }}
      transition={{ type: "spring", stiffness: 400, damping: 24 }}
      className={`group relative overflow-hidden inline-flex items-center justify-center gap-2 font-semibold tracking-wide judicial-glass text-slate-900 dark:text-gold-100 hover:border-gold-400/70 hover:shadow-[0_0_24px_-6px_rgba(223,170,56,0.45)] transition-all ${pad} ${
        disabled ? "opacity-45 cursor-not-allowed" : "cursor-pointer"
      } ${className}`}
    >
      <span className="relative z-10 inline-flex items-center gap-2">{children}</span>
    </motion.span>
  );

  if (href) {
    return <Link href={href}>{inner}</Link>;
  }
  return (
    <button type={type} onClick={onClick} disabled={disabled} className="inline-flex">
      {inner}
    </button>
  );
}

/**
 * Frosted Judicial Card with subtle gold corner accent and entrance animation.
 */
export function JudicialCard({
  children,
  className = "",
  delay = 0,
  hoverLift = true,
}: {
  children: React.ReactNode;
  className?: string;
  delay?: number;
  hoverLift?: boolean;
}) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 18 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, amount: 0.15 }}
      transition={{ duration: 0.48, delay, ease: [0.22, 1, 0.36, 1] }}
      whileHover={hoverLift ? { y: -3, transition: { duration: 0.2 } } : undefined}
      className={`relative rounded-2xl judicial-glass shadow-[0_12px_40px_-16px_rgba(0,0,0,0.45)] overflow-hidden ${className}`}
    >
      {/* Top hairline gold accent */}
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-x-0 top-0 h-[1px] bg-gradient-to-r from-transparent via-gold-400/60 to-transparent"
      />
      {children}
    </motion.div>
  );
}

/**
 * Editorial Serif Section Heading with animated gold rule.
 */
export function SectionHeading({
  eyebrow,
  title,
  subtitle,
}: {
  eyebrow: string;
  title: string;
  subtitle?: string;
}) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 14 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, amount: 0.3 }}
      transition={{ duration: 0.5 }}
      className="max-w-3xl"
    >
      <div className="inline-flex items-center gap-2 text-[11px] font-semibold uppercase tracking-[0.22em] text-gold-600 dark:text-gold-400">
        <span className="h-[1px] w-6 bg-gold-500" />
        <span>{eyebrow}</span>
      </div>
      <h2 className="mt-2 font-serif text-3xl sm:text-4xl font-bold tracking-tight text-slate-900 dark:text-[#f8f4ea]">
        {title}
      </h2>
      {subtitle && (
        <p className="mt-2.5 text-sm sm:text-base text-slate-600 dark:text-slate-300/90 leading-relaxed">
          {subtitle}
        </p>
      )}
    </motion.div>
  );
}

/**
 * Subtle ambient gold-and-navy judicial aura background.
 */
export function AuraBackground() {
  return (
    <div aria-hidden="true" className="pointer-events-none fixed inset-0 -z-10 overflow-hidden">
      <div className="absolute inset-0 judicial-grid opacity-70 dark:opacity-100" />
      <div className="absolute -top-40 left-1/4 w-[540px] h-[540px] rounded-full bg-gold-500/10 dark:bg-gold-500/[0.08] blur-[120px] animate-pulse-glow" />
      <div className="absolute top-1/3 -right-32 w-[480px] h-[480px] rounded-full bg-amber-700/10 dark:bg-blue-900/20 blur-[130px]" />
    </div>
  );
}
