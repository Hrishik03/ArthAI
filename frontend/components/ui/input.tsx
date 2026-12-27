import * as React from "react"
import { cn } from "@/lib/utils"

function Input({ className, type, ...props }: React.ComponentProps<"input">) {
  return (
    <input
      type={type}
      data-slot="input"
      className={cn(
        "w-full min-w-0 rounded-md border bg-transparent px-3 py-2 disabled:opacity-50 aria-invalid:border-red-700 focus-visible:ring-2 focus-visible:ring-[var(--green)]",
        className
      )}
      {...props}
    />
  )
}

export { Input }
