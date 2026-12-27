import type { ComponentProps } from "react";
import { cn } from "@/lib/utils";

export function Textarea({ className, ...props }: ComponentProps<"textarea">) {
  return <textarea data-slot="textarea" className={cn(
    "min-h-20 w-full resize-y rounded-md border px-3 py-2 focus-visible:ring-2 focus-visible:ring-[var(--green)] disabled:opacity-60",
    className
  )} {...props} />;
}
