import { SearchX, TriangleAlert, type LucideIcon } from "lucide-react";
import type { ReactNode } from "react";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import type { ApiError } from "@/lib/api";
import { errorText } from "@/lib/words";

/** Grey shapes where the content will be. The words are for screen readers. */
export function Loading({ children, rows = 3 }: { children: ReactNode; rows?: number }) {
  return (
    <div role="status" className="space-y-4">
      <span className="sr-only">{children}</span>
      {Array.from({ length: rows }, (_, row) => (
        <div key={row} className="panel flex items-center gap-4 p-5">
          <Skeleton className="size-12 rounded-full" />
          <div className="flex-1 space-y-2.5">
            <Skeleton className="h-4 w-2/5" />
            <Skeleton className="h-3 w-3/5" />
          </div>
        </div>
      ))}
    </div>
  );
}

export function Failure({ error, onRetry }: { error: ApiError; onRetry?: () => void }) {
  return (
    <div
      role="alert"
      className="border-warning/40 bg-warning-soft text-warning-ink flex gap-3 rounded-lg border p-4"
    >
      <TriangleAlert aria-hidden="true" className="mt-0.5 size-5 shrink-0" />
      <div className="space-y-3">
        <p>{errorText(error)}</p>
        {onRetry && (
          <Button type="button" variant="outline" size="sm" onClick={onRetry}>
            Try again
          </Button>
        )}
      </div>
    </div>
  );
}

export function EmptyState({
  icon: Icon = SearchX,
  title,
  children,
}: {
  icon?: LucideIcon;
  title: string;
  children?: ReactNode;
}) {
  return (
    <div className="panel flex flex-col items-center gap-3 px-6 py-12 text-center">
      <span className="bg-accent text-primary grid size-14 place-items-center rounded-full">
        <Icon aria-hidden="true" className="size-7" />
      </span>
      <p className="text-lg font-bold">{title}</p>
      {children && <div className="text-muted-foreground max-w-prose space-y-3">{children}</div>}
    </div>
  );
}
