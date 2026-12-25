import type { Metadata } from "next";
import { Suspense } from "react";
import { StopPage } from "@/components/passenger/StopPage";

export const metadata: Metadata = { title: "Stop Details" };

export default function Page() {
  return (
    <Suspense>
      <StopPage />
    </Suspense>
  );
}
