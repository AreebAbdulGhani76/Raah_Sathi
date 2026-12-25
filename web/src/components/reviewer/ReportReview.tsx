"use client";

import { ArrowLeft, Check, MessageCircleQuestion, X, type LucideIcon } from "lucide-react";
import Link from "next/link";
import { useState, type FormEvent, type ReactNode } from "react";
import { FormField } from "@/components/shared/FormField";
import { Failure, Loading } from "@/components/shared/Status";
import { ReportBadge } from "@/components/shared/StatusBadge";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { Textarea } from "@/components/ui/textarea";
import { callApi, type ApiError } from "@/lib/api";
import type { ReportDetails, ReportStatus } from "@/lib/types";
import { COORD_STATUSES, formatTime, ISSUE_TYPES } from "@/lib/words";
import { useReviewerApi } from "./session";

type Decision = Exclude<ReportStatus, "pending">;

const DECISIONS: Record<Decision, { label: string; icon: LucideIcon; about: string }> = {
  accepted: {
    label: "Approve",
    icon: Check,
    about: "This is final. It does not change any route by itself.",
  },
  rejected: { label: "Reject", icon: X, about: "This is final." },
  needs_more_information: {
    label: "Request Information",
    icon: MessageCircleQuestion,
    about: "The report stays open. Riders leave no contact details, so nobody is notified.",
  },
};

export function ReportReview({ id }: { id: string }) {
  const { data, error, loading, reload } = useReviewerApi<ReportDetails>({
    path: `/api/admin/feedback/${encodeURIComponent(id)}`,
  });
  return (
    <>
      <Link href="/reviewer/pending" className="text-link inline-flex min-h-11 items-center gap-2">
        <ArrowLeft aria-hidden="true" className="size-5" />
        Pending Reports
      </Link>
      {loading && <Loading>Loading the report…</Loading>}
      {error && <Failure error={error} onRetry={error.status === 404 ? undefined : reload} />}
      {data && <Report report={data} onDecided={reload} />}
    </>
  );
}

function Fact({ name, children }: { name: string; children: ReactNode }) {
  return (
    <div>
      <dt className="text-muted-foreground text-sm">{name}</dt>
      <dd className="font-medium break-words whitespace-pre-wrap">{children}</dd>
    </div>
  );
}

function Report({ report, onDecided }: { report: ReportDetails; onDecided: () => void }) {
  const [deciding, setDeciding] = useState<Decision>();
  const closed = report.status === "accepted" || report.status === "rejected";
  return (
    <>
      <div className="flex flex-wrap items-center gap-4">
        <h1 className="text-secondary text-3xl font-extrabold">
          {ISSUE_TYPES[report.issue_type] ?? report.issue_type}
        </h1>
        <ReportBadge status={report.status} />
      </div>
      <dl className="panel grid gap-5 p-6 sm:grid-cols-2">
        <Fact name="Reported on">{formatTime(report.created_at)}</Fact>
        <Fact name="Reference ID">{report.feedback_id}</Fact>
        <Fact name="Route">{report.route_id ?? "Not given"}</Fact>
        <Fact name="Stop">{report.stop_name ?? "Not given"}</Fact>
        <Fact name="Description">{report.description}</Fact>
        <Fact name="Suggested correction">{report.suggested_correction ?? "Not given"}</Fact>
      </dl>
      {closed ? (
        <p>This report has a final decision.</p>
      ) : (
        <div role="group" aria-label="Decision" className="flex flex-wrap gap-3">
          {(Object.keys(DECISIONS) as Decision[]).map((decision) => {
            const { label, icon: Icon } = DECISIONS[decision];
            return (
              <Button
                key={decision}
                type="button"
                variant={decision === "accepted" ? "default" : "outline"}
                onClick={() => setDeciding(decision)}
              >
                <Icon aria-hidden="true" />
                {label}
              </Button>
            );
          })}
        </div>
      )}
      <Dialog open={Boolean(deciding)} onOpenChange={() => setDeciding(undefined)}>
        {deciding && <Decide report={report} decision={deciding} onDecided={onDecided} />}
      </Dialog>
      <History report={report} />
      <Source report={report} />
    </>
  );
}

function Decide({
  report,
  decision,
  onDecided,
}: {
  report: ReportDetails;
  decision: Decision;
  onDecided: () => void;
}) {
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<ApiError>();
  const { label, about } = DECISIONS[decision];

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setSending(true);
    setError(undefined);
    try {
      await callApi({
        path: `/api/admin/feedback/${report.feedback_id}`,
        method: "PATCH",
        body: {
          status: decision,
          note: form.get("note"),
          corrected_value: String(form.get("correction") ?? "").trim() || null,
        },
      });
      onDecided();
    } catch (failure) {
      setError(failure as ApiError);
      setSending(false);
    }
  }

  return (
    <DialogContent className="bg-card">
      <DialogHeader>
        <DialogTitle className="text-xl font-bold">{label}</DialogTitle>
        <DialogDescription>{about}</DialogDescription>
      </DialogHeader>
      <form onSubmit={submit} className="space-y-4">
        <FormField id="note" label="Reason and evidence">
          <Textarea id="note" name="note" rows={3} maxLength={1000} required />
        </FormField>
        {decision === "accepted" && (
          <FormField id="correction" label="Correct value" optional>
            <Input
              id="correction"
              name="correction"
              maxLength={200}
              defaultValue={report.suggested_correction ?? ""}
            />
          </FormField>
        )}
        {error && <Failure error={error} />}
        <Button type="submit" className="w-full" disabled={sending}>
          {sending ? "Saving…" : "Save decision"}
        </Button>
      </form>
    </DialogContent>
  );
}

function History({ report }: { report: ReportDetails }) {
  return (
    <section aria-labelledby="history" className="space-y-3">
      <h2 id="history" className="text-secondary text-xl font-bold">
        Review History
      </h2>
      {report.decisions.length === 0 && <p>No decision yet.</p>}
      <ol className="space-y-3">
        {report.decisions.map((decision) => (
          <li key={decision.created_at} className="panel space-y-2 p-5">
            <ReportBadge status={decision.status} />
            <p className="break-words whitespace-pre-wrap">{decision.note}</p>
            {decision.correction && (
              <p>
                In the dataset: {decision.correction.original_value ?? "not listed"}. Correct value:{" "}
                {decision.correction.corrected_value ?? "not given"}.
              </p>
            )}
            <p className="text-muted-foreground text-sm break-all">
              {formatTime(decision.created_at)}, reviewer {decision.reviewer_id}
            </p>
          </li>
        ))}
      </ol>
    </section>
  );
}

function Source({ report }: { report: ReportDetails }) {
  if (report.source_rows.length === 0) return null;
  return (
    <section aria-labelledby="source" className="space-y-3">
      <h2 id="source" className="text-secondary text-xl font-bold">
        In the Dataset
      </h2>
      <div className="panel overflow-hidden">
        <Table>
          <TableHeader className="bg-muted/60">
            <TableRow>
              {["Route", "Number", "Stop", "Coordinates", "CSV line"].map((name) => (
                <TableHead key={name} scope="col" className="px-4 font-bold">
                  {name}
                </TableHead>
              ))}
            </TableRow>
          </TableHeader>
          <TableBody>
            {report.source_rows.map((row) => {
              const reported = Boolean(report.route_id) && row.stop_name === report.stop_name;
              return (
                <TableRow
                  key={row.source_line}
                  className={reported ? "bg-warning-soft" : undefined}
                >
                  <TableCell className="px-4">{row.route_id}</TableCell>
                  <TableCell className="px-4">{row.stop_sequence}</TableCell>
                  <TableCell className="px-4">
                    {row.stop_name}
                    {reported && <strong> (reported)</strong>}
                  </TableCell>
                  <TableCell className="px-4">
                    {row.latitude !== null && `${row.latitude}, ${row.longitude}. `}
                    {COORD_STATUSES[row.coord_status] ?? row.coord_status}
                  </TableCell>
                  <TableCell className="px-4">{row.source_line}</TableCell>
                </TableRow>
              );
            })}
          </TableBody>
        </Table>
      </div>
    </section>
  );
}
