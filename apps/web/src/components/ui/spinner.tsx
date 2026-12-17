import { Loader2 } from "lucide-react";
import { cn } from "@/lib/utils";

export function Spinner({
  className,
  label = "Loading...",
}: {
  className?: string;
  label?: string;
}) {
  return (
    <div className={cn("flex items-center justify-center gap-2 text-brand-muted", className)}>
      <Loader2 className="h-5 w-5 animate-spin text-brand-blue" />
      {label ? <span className="text-sm font-medium">{label}</span> : null}
    </div>
  );
}
