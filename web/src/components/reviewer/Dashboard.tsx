"use client";

import {
  ArrowRight,
  CircleCheck,
  CircleX,
  FileText,
  Inbox,
  MessageCircleQuestion,
  type LucideIcon,
} from "lucide-react";
import Link from "next/link";
import { EmptyState, Failure, Loading } from "@/components/shared/Status";
import { Skeleton } from "@/components/ui/skeleton";
import { withQuery } from "@/lib/api";
import type { ReportPage, ReportStatus } from "@/lib/types";
import { REPORT_STATUSES } from "@/lib/words";
import { ReportTable } from "./ReportTable";
import { useReviewerApi } from "./session";

const RECENT = 5;
const CARDS: [ReportStatus, LucideIcon, string][] = [
  ["pending", FileText, "/reviewer/pending"],
  ["needs_more_information", MessageCircleQuestion, "/reviewer/pending"],
  ["accepted", CircleCheck, "/reviewer/reviewed"],
  ["rejected", CircleX, "/reviewer/reviewed"],
];

export function Dashboard() {
  const all = useReviewerApi<ReportPage>({ path: "/api/admin/feedback?limit=1" });
  return (
    <>
      <div>
        <h1 className="text-secondary text-3xl font-extrabold">Dashboard</h1>
        <p className="text-muted-foreground">Review and manage user reports</p>
      </div>
      <ul className="grid grid-cols-2 gap-3 sm:gap-4 xl:grid-cols-4">
        {CARDS.map(([status, icon, page]) => (
          <li key={status}>
            <CountCard status={status} icon={icon} page={page} />
          </li>
        ))}
      </ul>
      <section aria-labelledby="recent" className="space-y-4">
        <div className="flex items-center justify-between gap-4">
          <h2 id="recent" className="text-secondary text-xl font-bold">
            Recent Reports
          </h2>
          <Link href="/reviewer/pending" className="text-link flex min-h-11 items-center gap-1">
            View All
            <ArrowRight aria-hidden="true" className="size-4" />
          </Link>
        </div>
        {all.loading && <Loading>Loading reports…</Loading>}
        {all.error && <Failure error={all.error} onRetry={all.reload} />}
        {all.data && <Recent total={all.data.total} />}
      </section>
    </>
  );
}

function CountCard({
  status,
  icon: Icon,
  page,
}: {
  status: ReportStatus;
  icon: LucideIcon;
  page: string;
}) {
  const { data, error } = useReviewerApi<ReportPage>({
    path: `/api/admin/feedback?status=${status}&limit=1`,
  });
  return (
    <Link
      href={withQuery(page, { status })}
      className="panel hover:border-primary/60 flex h-full flex-col gap-3 p-4 transition-colors sm:flex-row sm:items-center sm:p-5"
    >
      <Icon aria-hidden="true" className="text-primary size-9 shrink-0" />
      <span>
        <span className="text-secondary block text-3xl font-extrabold">
          {data ? data.total : error ? "–" : <Skeleton className="h-9 w-10" />}
        </span>
        <span>{REPORT_STATUSES[status]}</span>
      </span>
    </Link>
  );
}

/** The API lists the oldest first, so the newest are at the end. */
function Recent({ total }: { total: number }) {
  const { data, error, loading, reload } = useReviewerApi<ReportPage>({
    path: `/api/admin/feedback?limit=${RECENT}&offset=${Math.max(0, total - RECENT)}`,
  });
  if (loading) return <Loading>Loading reports…</Loading>;
  if (error) return <Failure error={error} onRetry={reload} />;
  if (!data || data.reports.length === 0) return <EmptyState icon={Inbox} title="No reports yet" />;
  return <ReportTable reports={[...data.reports].reverse()} />;
}
