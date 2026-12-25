import { Suspense } from "react";
import { LoginPage } from "@/components/reviewer/LoginPage";

export default function Page() {
  return (
    <Suspense>
      <LoginPage />
    </Suspense>
  );
}
