"use client";

import type { ComponentProps } from "react";
import { Accordion as Primitive } from "radix-ui";
import { ChevronDown } from "lucide-react";
import { cn } from "@/lib/utils";

export const Accordion = Primitive.Root;
export const AccordionItem = Primitive.Item;

export function AccordionTrigger({ className, children, ...props }: ComponentProps<typeof Primitive.Trigger>) {
  return <Primitive.Header asChild>
    <h3>
      <Primitive.Trigger className={cn(
        "group w-full text-start [&>svg]:motion-safe:transition-transform data-[state=open]:[&>svg]:rotate-180",
        className,
      )} {...props}>
        {children}
        <ChevronDown aria-hidden="true" />
      </Primitive.Trigger>
    </h3>
  </Primitive.Header>;
}

export const AccordionContent = Primitive.Content;
