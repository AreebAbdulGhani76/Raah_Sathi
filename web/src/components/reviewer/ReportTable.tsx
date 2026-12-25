import Link from "next/link";
import { ReportBadge } from "@/components/shared/StatusBadge";
import { Button } from "@/components/ui/button";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import type { Report } from "@/lib/types";
import { formatDate, ISSUE_TYPES } from "@/lib/words";

export function ReportTable({ reports }: { reports: Report[] }) {
  return (
    <div className="panel overflow-hidden">
      <Table>
        <TableHeader className="bg-muted/60">
          <TableRow>
            {["Issue", "Reported On", "Status", "Action"].map((name) => (
              <TableHead key={name} scope="col" className="px-4 font-bold">
                {name}
              </TableHead>
            ))}
          </TableRow>
        </TableHeader>
        <TableBody>
          {reports.map((report) => {
            const open = report.status === "pending" || report.status === "needs_more_information";
            const issue = ISSUE_TYPES[report.issue_type] ?? report.issue_type;
            return (
              <TableRow key={report.feedback_id}>
                <TableCell className="min-w-60 px-4 whitespace-normal">
                  <p className="font-bold">{issue}</p>
                  <p>
                    {[report.route_id && `Route ${report.route_id}`, report.stop_name]
                      .filter(Boolean)
                      .join(", ")}
                  </p>
                  <p className="text-muted-foreground line-clamp-2 break-words">
                    {report.description}
                  </p>
                </TableCell>
                <TableCell className="px-4">{formatDate(report.created_at)}</TableCell>
                <TableCell className="px-4">
                  <ReportBadge status={report.status} />
                </TableCell>
                <TableCell className="px-4">
                  <Button asChild size="sm" variant={open ? "default" : "outline"}>
                    <Link href={`/reviewer/reports/${report.feedback_id}`}>
                      {open ? "Review" : "View"}
                      <span className="sr-only">: {issue}</span>
                    </Link>
                  </Button>
                </TableCell>
              </TableRow>
            );
          })}
        </TableBody>
      </Table>
    </div>
  );
}
