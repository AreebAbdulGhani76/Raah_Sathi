import type { Metadata } from "next";
import { Suspense } from "react";
import { ResultsPage } from "@/components/passenger/ResultsPage";

export const metadata: Metadata = { title: "Route Results" };

export default function Page() {
  return (
    <Suspense>
      <ResultsPage />
    </Suspense>
  );
}
