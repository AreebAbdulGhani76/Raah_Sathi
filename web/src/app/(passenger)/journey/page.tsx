import type { Metadata } from "next";
import { Suspense } from "react";
import { JourneyPage } from "@/components/passenger/JourneyPage";

export const metadata: Metadata = { title: "Journey Details" };

export default function Page() {
  return (
    <Suspense>
      <JourneyPage />
    </Suspense>
  );
}
