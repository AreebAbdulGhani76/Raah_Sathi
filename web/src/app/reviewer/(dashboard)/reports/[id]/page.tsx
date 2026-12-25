import { ReportReview } from "@/components/reviewer/ReportReview";

export default async function Page({ params }: PageProps<"/reviewer/reports/[id]">) {
  return <ReportReview id={(await params).id} />;
}
