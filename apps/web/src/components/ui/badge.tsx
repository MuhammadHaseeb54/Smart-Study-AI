import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";

const badgeVariants = cva(
  "inline-flex items-center gap-1 rounded-full px-3 py-1 text-xs font-semibold",
  {
    variants: {
      variant: {
        blue: "bg-brand-blue-soft text-brand-blue",
        coral: "bg-brand-coral-soft text-brand-coral",
        green: "bg-brand-green-soft text-brand-green-dark",
        yellow: "bg-brand-yellow-soft text-brand-yellow-dark",
        cream: "bg-brand-cream text-brand-ink border border-brand-cream-dark",
        outline: "border border-brand-cream-dark bg-white text-brand-muted",
      },
    },
    defaultVariants: {
      variant: "blue",
    },
  }
);

export interface BadgeProps
  extends React.HTMLAttributes<HTMLSpanElement>,
    VariantProps<typeof badgeVariants> {}

export function Badge({ className, variant, ...props }: BadgeProps) {
  return <span className={cn(badgeVariants({ variant }), className)} {...props} />;
}
