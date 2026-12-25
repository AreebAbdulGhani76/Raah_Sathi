import { Suspense } from "react";
import { ReportList } from "@/components/reviewer/ReportList";

export default function Page() {
  return (
    <Suspense>
      <ReportList title="Reviewed Reports" statuses={["accepted", "rejected"]} />
    </Suspense>
  );
}
