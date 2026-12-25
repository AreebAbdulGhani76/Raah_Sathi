import type { Metadata } from "next";
import { Suspense } from "react";
import { ReportForm } from "@/components/passenger/ReportForm";

export const metadata: Metadata = { title: "Report an Issue" };

export default function Page() {
  return (
    <Suspense>
      <ReportForm />
    </Suspense>
  );
}
