import Link from "next/link";
import { cn } from "@/lib/utils";

interface LogoProps {
  href?: string;
  size?: "sm" | "md" | "lg";
  className?: string;
  subtitle?: string;
}

export function Logo({ href = "/", size = "md", className, subtitle }: LogoProps) {
  const iconSize = size === "sm" ? "h-9 w-9" : size === "lg" ? "h-12 w-12" : "h-10 w-10";
  const textSize = size === "sm" ? "text-lg" : size === "lg" ? "text-2xl" : "text-xl";

  const content = (
    <span className={cn("inline-flex items-center gap-2.5", className)}>
      <span
        className={cn(
          "flex items-center justify-center rounded-xl bg-brand-blue text-white shadow-sm",
          iconSize
        )}
      >
        <svg viewBox="0 0 36 36" fill="none" className="h-6 w-6" aria-hidden="true">
          <path
            d="M6 10.5C6 8.84 7.34 7.5 9 7.5H15.5C17.16 7.5 18 8.84 18 10.5V27.5C18 26.2 16.9 25.2 15.5 25.2H9C7.34 25.2 6 23.86 6 22.2V10.5Z"
            fill="white"
            fillOpacity="0.95"
          />
          <path
            d="M30 10.5C30 8.84 28.66 7.5 27 7.5H20.5C18.84 7.5 18 8.84 18 10.5V27.5C18 26.2 19.1 25.2 20.5 25.2H27C28.66 25.2 30 23.86 30 22.2V10.5Z"
            fill="#F3F0E8"
            fillOpacity="0.9"
          />
          <circle cx="27.5" cy="9.5" r="4.5" fill="#E65B45" />
          <path d="M27.5 6.8V12.2M24.8 9.5H30.2" stroke="white" strokeWidth="1.5" strokeLinecap="round" />
        </svg>
      </span>
      <span className="flex flex-col">
        <span className={cn("font-extrabold leading-tight tracking-tight text-brand-ink", textSize)}>
          SmartStudy <span className="text-brand-blue">AI</span>
        </span>
        {subtitle ? (
          <span className="text-[11px] font-semibold uppercase tracking-wider text-brand-muted">
            {subtitle}
          </span>
        ) : null}
      </span>
    </span>
  );

  if (!href) return content;
  return (
    <Link href={href} className="focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-blue rounded-xl">
      {content}
    </Link>
  );
}
