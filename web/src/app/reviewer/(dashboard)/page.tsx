import { Suspense } from "react";
import { Dashboard } from "@/components/reviewer/Dashboard";

export default function Page() {
  return (
    <Suspense>
      <Dashboard />
    </Suspense>
  );
}
