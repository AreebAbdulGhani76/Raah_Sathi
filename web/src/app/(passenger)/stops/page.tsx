import type { Metadata } from "next";
import { Suspense } from "react";
import { StopsPage } from "@/components/passenger/StopsPage";

export const metadata: Metadata = { title: "Explore Stops" };

export default function Page() {
  return (
    <Suspense>
      <StopsPage />
    </Suspense>
  );
}
