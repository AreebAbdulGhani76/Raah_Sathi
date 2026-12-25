import { TriangleAlert } from "lucide-react";

export function DirectionNote({ policy }: { policy: string }) {
  return (
    <p className="border-warning/40 bg-warning-soft text-warning-ink flex gap-3 rounded-lg border px-4 py-3 text-sm">
      <TriangleAlert aria-hidden="true" className="size-5 shrink-0" />
      {policy === "listed_order"
        ? "Directions follow the order of stops in the dataset. This is not confirmed, and the way back can differ."
        : "The direction is not confirmed."}
    </p>
  );
}
