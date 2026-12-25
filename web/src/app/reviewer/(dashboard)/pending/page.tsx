import { Suspense } from "react";
import { ReportList } from "@/components/reviewer/ReportList";

export default function Page() {
  return (
    <Suspense>
      <ReportList title="Pending Reports" statuses={["pending", "needs_more_information"]} />
    </Suspense>
  );
}
