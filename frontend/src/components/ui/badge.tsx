import { forwardRef, type HTMLAttributes } from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";

const badgeVariants = cva(
  "inline-flex items-center gap-1.5 rounded-sm border px-2 py-0.5 text-2xs font-medium",
  {
    variants: {
      tone: {
        neutral: "border-line bg-canvas text-ink-secondary",
        accent: "border-accent-line bg-accent-soft text-accent",
        verified: "border-verified-line bg-verified-bg text-verified-fg",
        mismatch: "border-mismatch-line bg-mismatch-bg text-mismatch-fg",
        incomplete: "border-incomplete-line bg-incomplete-bg text-incomplete-fg",
        unresolved: "border-unresolved-line bg-unresolved-bg text-unresolved-fg",
        conflict: "border-conflict-line bg-conflict-bg text-conflict-fg",
        retraction: "border-retraction-line bg-retraction-bg text-retraction-fg",
      },
    },
    defaultVariants: { tone: "neutral" },
  },
);

export interface BadgeProps
  extends HTMLAttributes<HTMLSpanElement>,
    VariantProps<typeof badgeVariants> {}

export const Badge = forwardRef<HTMLSpanElement, BadgeProps>(({ className, tone, ...props }, ref) => {
  return <span ref={ref} className={cn(badgeVariants({ tone }), className)} {...props} />;
});
Badge.displayName = "Badge";

export { badgeVariants };
