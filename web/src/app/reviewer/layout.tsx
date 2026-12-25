import type { Metadata } from "next";
import type { ReactNode } from "react";

export const metadata: Metadata = {
  title: "Reviewer",
  robots: { index: false, follow: false },
};

export default function ReviewerLayout({ children }: { children: ReactNode }) {
  return children;
}
