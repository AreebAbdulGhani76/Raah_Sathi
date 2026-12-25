"use client";

import { Inbox } from "lucide-react";
import Link from "next/link";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import type { FormEvent } from "react";
import { FormField } from "@/components/shared/FormField";
import { EmptyState, Failure, Loading } from "@/components/shared/Status";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { NativeSelect, NativeSelectOption } from "@/components/ui/native-select";
import { withQuery } from "@/lib/api";
import type { ReportPage, ReportStatus } from "@/lib/types";
import { count, ISSUE_TYPES, REPORT_STATUSES } from "@/lib/words";
import { ReportTable } from "./ReportTable";
import { useReviewerApi } from "./session";

const PAGE_SIZE = 25;
const FILTERS = ["issue_type", "route_id", "stop_name"] as const;

export function ReportList({ title, statuses }: { title: string; statuses: ReportStatus[] }) {
  const router = useRouter();
  const path = usePathname();
  const params = useSearchParams();
  const page = Math.max(1, Math.trunc(Number(params.get("page"))) || 1);
  const status = statuses.find((known) => known === params.get("status")) ?? statuses[0]!;
  const filters = Object.fromEntries(FILTERS.map((name) => [name, params.get(name)]));
  const { data, error, loading, reload } = useReviewerApi<ReportPage>({
    path: withQuery("/api/admin/feedback", {
      ...filters,
      status,
      limit: String(PAGE_SIZE),
      offset: String((page - 1) * PAGE_SIZE),
    }),
  });

  function filter(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const chosen = FILTERS.map((name) => [name, String(form.get(name)).trim()]);
    router.push(withQuery(path, { status, ...Object.fromEntries(chosen) }));
  }

  const pages = Math.max(1, Math.ceil((data?.total ?? 0) / PAGE_SIZE));
  const pageLink = (number: number) =>
    withQuery(path, { status, ...filters, page: String(number) });
  return (
    <>
      <h1 className="text-secondary text-3xl font-extrabold">{title}</h1>
      <nav aria-label="Status" className="flex flex-wrap gap-2">
        {statuses.map((known) => (
          <Button key={known} asChild variant={known === status ? "default" : "outline"}>
            <Link
              href={withQuery(path, { ...filters, status: known })}
              aria-current={known === status ? "true" : undefined}
            >
              {REPORT_STATUSES[known]}
            </Link>
          </Button>
        ))}
      </nav>
      <form
        key={params.toString()}
        onSubmit={filter}
        className="panel grid items-end gap-4 p-5 sm:grid-cols-2 xl:grid-cols-4"
      >
        <FormField id="issue_type" label="Issue">
          <NativeSelect id="issue_type" name="issue_type" defaultValue={filters.issue_type ?? ""}>
            <NativeSelectOption value="">All</NativeSelectOption>
            {Object.entries(ISSUE_TYPES).map(([value, words]) => (
              <NativeSelectOption key={value} value={value}>
                {words}
              </NativeSelectOption>
            ))}
          </NativeSelect>
        </FormField>
        <FormField id="route_id" label="Route ID">
          <Input
            id="route_id"
            name="route_id"
            defaultValue={filters.route_id ?? ""}
            maxLength={100}
          />
        </FormField>
        <FormField id="stop_name" label="Full stop name">
          <Input
            id="stop_name"
            name="stop_name"
            defaultValue={filters.stop_name ?? ""}
            maxLength={100}
          />
        </FormField>
        <Button type="submit" size="lg">
          Filter
        </Button>
      </form>
      {loading && <Loading>Loading reports…</Loading>}
      {error && <Failure error={error} onRetry={reload} />}
      {data && (
        <>
          <p role="status">{count(data.total, "report")}</p>
          {data.reports.length > 0 ? (
            <ReportTable reports={data.reports} />
          ) : (
            <EmptyState icon={Inbox} title="No reports here" />
          )}
        </>
      )}
      {pages > 1 && (
        <nav aria-label="Pages" className="flex flex-wrap items-center gap-4">
          {page > 1 && (
            <Button asChild variant="outline">
              <Link href={pageLink(page - 1)}>Previous</Link>
            </Button>
          )}
          <span>
            Page {page} of {pages}
          </span>
          {page < pages && (
            <Button asChild variant="outline">
              <Link href={pageLink(page + 1)}>Next</Link>
            </Button>
          )}
        </nav>
      )}
    </>
  );
}
