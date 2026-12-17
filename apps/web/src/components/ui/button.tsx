import * as React from "react";
import { Slot } from "@radix-ui/react-slot";
import { cva, type VariantProps } from "class-variance-authority";

import { cn } from "@/lib/utils";

const buttonVariants = cva(
  "inline-flex items-center justify-center gap-2 whitespace-nowrap rounded-xl text-sm font-semibold transition-all duration-150 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-blue focus-visible:ring-offset-2 disabled:pointer-events-none disabled:opacity-55 active:scale-[0.99]",
  {
    variants: {
      variant: {
        primary:
          "bg-brand-blue text-white shadow-sm hover:bg-brand-blue-dark",
        coral:
          "bg-brand-coral text-white shadow-sm hover:bg-brand-coral-dark",
        green:
          "bg-brand-green text-white shadow-sm hover:bg-brand-green-dark",
        outline:
          "border-2 border-brand-cream-dark bg-white text-brand-ink hover:border-brand-blue hover:text-brand-blue",
        ghost:
          "text-brand-ink hover:bg-brand-cream-dark/60",
        destructive:
          "bg-red-600 text-white shadow-sm hover:bg-red-700",
        soft:
          "bg-brand-blue-soft text-brand-blue hover:bg-brand-blue/15",
      },
      size: {
        sm: "h-9 px-3.5 text-xs",
        md: "h-11 px-5 text-sm",
        lg: "h-12 px-6 text-base",
        icon: "h-10 w-10",
      },
    },
    defaultVariants: {
      variant: "primary",
      size: "md",
    },
  }
);

export interface ButtonProps
  extends React.ButtonHTMLAttributes<HTMLButtonElement>,
    VariantProps<typeof buttonVariants> {
  asChild?: boolean;
}

export const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant, size, asChild = false, ...props }, ref) => {
    const Comp = asChild ? Slot : "button";
    return (
      <Comp
        className={cn(buttonVariants({ variant, size, className }))}
        ref={ref}
        {...props}
      />
    );
  }
);
Button.displayName = "Button";
