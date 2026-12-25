import {
  CircleAlert,
  CircleCheck,
  CircleX,
  ClipboardList,
  Clock,
  MessageCircleQuestion,
  ShieldCheck,
  type LucideIcon,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import type { Label, ReportStatus } from "@/lib/types";
import { REPORT_STATUSES } from "@/lib/words";

const GOOD = "bg-success-soft text-success-ink";
const CARE = "bg-warning-soft text-warning-ink";
const PLAIN = "bg-muted text-secondary";
const BAD = "bg-red-50 text-destructive";

// The icon and the words carry the meaning. Colour only repeats it.
const REPORT: Record<ReportStatus, [LucideIcon, string]> = {
  pending: [Clock, CARE],
  needs_more_information: [MessageCircleQuestion, PLAIN],
  accepted: [CircleCheck, GOOD],
  rejected: [CircleX, BAD],
};
const LABEL: Record<Label, [LucideIcon, string]> = {
  "Dataset-listed": [ClipboardList, PLAIN],
  "Partially checked": [ShieldCheck, PLAIN],
  "Needs verification": [CircleAlert, CARE],
  Reviewed: [CircleCheck, GOOD],
};

function Look({ look: [Icon, style], children }: { look: [LucideIcon, string]; children: string }) {
  return (
    <Badge className={`px-2.5 py-1 font-semibold ${style}`}>
      <Icon aria-hidden="true" />
      <span>{children}</span>
    </Badge>
  );
}

export function ReportBadge({ status }: { status: ReportStatus }) {
  return <Look look={REPORT[status]}>{REPORT_STATUSES[status]}</Look>;
}

export function VerificationBadge({ label }: { label: Label }) {
  return <Look look={LABEL[label]}>{label}</Look>;
}
