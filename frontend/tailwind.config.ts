import type { Config } from "tailwindcss";

/**
 * Design tokens follow docs/07_FRONTEND_UI_UX_SPEC.md.
 * One accessibility adjustment: muted text is #64748B (4.6:1 on the canvas)
 * instead of #94A3B8, which is reserved for non-text marks and disabled states.
 */
const config: Config = {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        canvas: "#FAFAFA",
        surface: "#FFFFFF",
        line: "#E5E7EB",
        "line-strong": "#CBD5E1",
        parchment: "#FBF9F4",
        "parchment-line": "#E9E4D8",
        ink: {
          DEFAULT: "#0F172A",
          secondary: "#475569",
          muted: "#64748B",
          faint: "#94A3B8",
        },
        accent: {
          DEFAULT: "#2563EB",
          hover: "#1D4ED8",
          soft: "#EFF6FF",
          line: "#BFDBFE",
        },
        verified: { bg: "#ECFDF5", fg: "#047857", line: "#A7F3D0" },
        mismatch: { bg: "#FFFBEB", fg: "#B45309", line: "#FDE68A" },
        incomplete: { bg: "#F0F9FF", fg: "#0369A1", line: "#BAE6FD" },
        unresolved: { bg: "#F1F5F9", fg: "#334155", line: "#CBD5E1" },
        conflict: { bg: "#FFF1F2", fg: "#BE123C", line: "#FECDD3" },
        retraction: { bg: "#FEF2F2", fg: "#991B1B", line: "#FECACA" },
      },
      fontFamily: {
        sans: [
          "Inter Variable",
          "Inter",
          "ui-sans-serif",
          "system-ui",
          "-apple-system",
          "Segoe UI",
          "sans-serif",
        ],
        serif: [
          "Newsreader Variable",
          "Newsreader",
          "Iowan Old Style",
          "Georgia",
          "serif",
        ],
        mono: [
          "JetBrains Mono Variable",
          "JetBrains Mono",
          "ui-monospace",
          "SFMono-Regular",
          "Menlo",
          "monospace",
        ],
      },
      fontSize: {
        "2xs": ["0.75rem", { lineHeight: "1.1rem" }],
        xs: ["0.8125rem", { lineHeight: "1.25rem" }],
        sm: ["0.875rem", { lineHeight: "1.4rem" }],
        base: ["0.9375rem", { lineHeight: "1.55rem" }],
        lg: ["1.0625rem", { lineHeight: "1.65rem" }],
        xl: ["1.25rem", { lineHeight: "1.6rem" }],
        "2xl": ["1.5rem", { lineHeight: "1.6rem" }],
        "3xl": ["1.875rem", { lineHeight: "1.2" }],
        "4xl": ["2.25rem", { lineHeight: "1.12" }],
        "5xl": ["2.75rem", { lineHeight: "1.06" }],
      },
      borderRadius: {
        sm: "3px",
        md: "6px",
        lg: "8px",
        xl: "12px",
        "2xl": "16px",
      },
      boxShadow: {
        panel: "0 1px 2px rgba(15, 23, 42, 0.04), 0 8px 24px rgba(15, 23, 42, 0.06)",
        overlay: "0 16px 48px rgba(15, 23, 42, 0.16)",
      },
      transitionTimingFunction: {
        standard: "cubic-bezier(0.2, 0.7, 0.3, 1)",
      },
      keyframes: {
        "progress-slide": {
          "0%": { transform: "translateX(-100%)" },
          "100%": { transform: "translateX(400%)" },
        },
        "fade-in": {
          from: { opacity: "0" },
          to: { opacity: "1" },
        },
        "sheet-in": {
          from: { transform: "translateX(24px)", opacity: "0" },
          to: { transform: "translateX(0)", opacity: "1" },
        },
      },
      animation: {
        "progress-slide": "progress-slide 1.6s ease-in-out infinite",
        "fade-in": "fade-in 160ms ease-out",
        "sheet-in": "sheet-in 200ms cubic-bezier(0.2, 0.7, 0.3, 1)",
      },
      maxWidth: {
        content: "1280px",
        prose: "72ch",
      },
    },
  },
  plugins: [],
};

export default config;
