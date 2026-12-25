import { Suspense } from "react";
import { DatasetPage } from "@/components/reviewer/DatasetPage";

export default function Page() {
  return (
    <Suspense>
      <DatasetPage />
    </Suspense>
  );
}
