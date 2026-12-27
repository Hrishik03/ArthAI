import { LoaderCircle } from "lucide-react";

export function Spinner() {
  return <LoaderCircle aria-hidden="true" className="inline-block size-4 shrink-0 align-middle motion-safe:animate-spin" />;
}
