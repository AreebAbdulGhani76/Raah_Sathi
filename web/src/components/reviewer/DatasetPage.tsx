"use client";

import { Failure, Loading } from "@/components/shared/Status";
import { useApi } from "@/lib/api";
import type { DatasetInfo } from "@/lib/types";
import { COORD_STATUSES, formatTime } from "@/lib/words";

export function DatasetPage() {
  const { data, error, loading, reload } = useApi<DatasetInfo>({ path: "/api/dataset/info" });
  return (
    <>
      <h1 className="text-secondary text-3xl font-extrabold">Dataset Information</h1>
      {loading && <Loading>Loading…</Loading>}
      {error && <Failure error={error} onRetry={reload} />}
      {data && (
        <div className="grid gap-5 md:grid-cols-2">
          <Facts
            title="Size"
            facts={{ Rows: data.row_count, Routes: data.route_count, Stops: data.stop_count }}
          />
          <Facts title="Rows by bus category" facts={data.category_counts} />
          <Facts
            title="Rows by coordinate status"
            facts={Object.fromEntries(
              Object.entries(data.coord_status_counts).map(([status, rows]) => [
                COORD_STATUSES[status] ?? status,
                rows,
              ]),
            )}
          />
          <Facts
            title="Source"
            facts={{
              File: data.source_file,
              "Checked at": formatTime(data.validated_at),
              "Version (SHA-256)": data.dataset_version,
            }}
          />
          {data.warnings.length > 0 && (
            <section className="panel space-y-3 p-6 md:col-span-2">
              <h2 className="text-lg font-bold">Warnings from the import check</h2>
              <ul className="list-disc space-y-1 pl-5 break-words">
                {data.warnings.map((warning) => (
                  <li key={warning}>{warning}</li>
                ))}
              </ul>
            </section>
          )}
        </div>
      )}
    </>
  );
}

function Facts({ title, facts }: { title: string; facts: Record<string, string | number> }) {
  return (
    <section className="panel space-y-3 p-6">
      <h2 className="text-lg font-bold">{title}</h2>
      <dl className="space-y-2">
        {Object.entries(facts).map(([name, value]) => (
          <div key={name} className="flex justify-between gap-4">
            <dt className="text-muted-foreground shrink-0">{name}</dt>
            <dd className="text-right font-semibold break-all">
              {typeof value === "number" ? value.toLocaleString("en-GB") : value}
            </dd>
          </div>
        ))}
      </dl>
    </section>
  );
}
