"use client";

import { ClipboardCheck, Clock, Database, LayoutDashboard, LogOut, Menu } from "lucide-react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useState, type ReactNode } from "react";
import { Logo } from "@/components/brand/Logo";
import { Failure, Loading } from "@/components/shared/Status";
import { Button } from "@/components/ui/button";
import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetTitle,
  SheetTrigger,
} from "@/components/ui/sheet";
import { callApi } from "@/lib/api";
import type { ReportPage } from "@/lib/types";
import { useReviewerApi } from "./session";

const LINKS = [
  { href: "/reviewer", label: "Dashboard", icon: LayoutDashboard },
  { href: "/reviewer/pending", label: "Pending Reports", icon: Clock },
  { href: "/reviewer/reviewed", label: "Reviewed Reports", icon: ClipboardCheck },
  { href: "/reviewer/dataset", label: "Dataset Information", icon: Database },
];

/** The frame of the dashboard. Its pages appear only after the backend accepts the login. */
export function DashboardShell({ children }: { children: ReactNode }) {
  const router = useRouter();
  const [open, setOpen] = useState(false);
  const { data, error, reload } = useReviewerApi<ReportPage>({
    path: "/api/admin/feedback?limit=1",
  });

  async function logout() {
    // Even if this fails, the login page is the right place to go.
    await callApi({ path: "/api/reviewer/logout", method: "POST" }).catch(() => {});
    router.replace("/reviewer/login");
  }

  const menu = <Menubar onLogout={logout} onNavigate={() => setOpen(false)} />;
  return (
    <>
      <header className="bg-card sticky top-0 z-40 flex h-18 items-center justify-between border-b px-4 sm:px-6">
        <Link href="/" className="rounded-md">
          <Logo />
        </Link>
        <Sheet open={open} onOpenChange={setOpen}>
          <SheetTrigger asChild>
            <Button variant="ghost" size="icon" className="lg:hidden">
              <Menu aria-hidden="true" className="size-6" />
              <span className="sr-only">Open menu</span>
            </Button>
          </SheetTrigger>
          <SheetContent side="left" className="bg-card w-72 p-6">
            <SheetTitle>
              <Logo />
            </SheetTitle>
            <SheetDescription className="sr-only">Pages of the dashboard</SheetDescription>
            {menu}
          </SheetContent>
        </Sheet>
      </header>
      <div className="flex flex-1">
        <aside className="bg-muted/60 hidden w-64 shrink-0 border-r p-4 lg:block">{menu}</aside>
        <main id="content" className="min-w-0 flex-1 px-4 py-8 sm:px-8">
          <div className="mx-auto max-w-5xl space-y-8">
            {error ? (
              <Failure error={error} onRetry={reload} />
            ) : data ? (
              children
            ) : (
              <Loading>Checking your login…</Loading>
            )}
          </div>
        </main>
      </div>
    </>
  );
}

function Menubar({ onLogout, onNavigate }: { onLogout: () => void; onNavigate: () => void }) {
  const path = usePathname();
  return (
    <nav aria-label="Dashboard" className="flex flex-col gap-1">
      {LINKS.map(({ href, label, icon: Icon }) => (
        <Link
          key={href}
          href={href}
          onClick={onNavigate}
          aria-current={path === href ? "page" : undefined}
          className="hover:bg-accent aria-[current=page]:bg-primary aria-[current=page]:text-primary-foreground flex h-12 items-center gap-3 rounded-lg px-4 font-semibold"
        >
          <Icon aria-hidden="true" className="size-5" />
          {label}
        </Link>
      ))}
      <Button
        type="button"
        variant="ghost"
        className="h-12 justify-start gap-3 px-4 text-base"
        onClick={onLogout}
      >
        <LogOut aria-hidden="true" className="size-5" />
        Logout
      </Button>
    </nav>
  );
}
