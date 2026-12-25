"use client";

import { cn } from "cn";
import { Menu } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";
import { Logo } from "@/components/brand/Logo";
import { Button } from "@/components/ui/button";
import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetTitle,
  SheetTrigger,
} from "@/components/ui/sheet";

const LINKS = [
  { href: "/", label: "Home", pages: ["/"] },
  { href: "/results", label: "Find Routes", pages: ["/results", "/journey"] },
  { href: "/stops", label: "Explore Stops", pages: ["/stops", "/stops/details"] },
  { href: "/report", label: "Report an Issue", pages: ["/report"] },
];

export function Navbar() {
  const path = usePathname();
  const [open, setOpen] = useState(false);
  const current = (pages: string[]) => (pages.includes(path) ? ("page" as const) : undefined);

  return (
    <header className="bg-card/95 sticky top-0 z-40 border-b backdrop-blur">
      <div className="mx-auto flex h-18 max-w-6xl items-center justify-between gap-6 px-4 sm:px-6">
        <Link href="/" className="rounded-md">
          <Logo />
        </Link>
        <nav aria-label="Main" className="hidden items-center gap-1 lg:flex">
          {LINKS.map(({ href, label, pages }) => (
            <Link
              key={href}
              href={href}
              aria-current={current(pages)}
              className="hover:text-primary aria-[current=page]:text-primary aria-[current=page]:after:bg-primary relative flex h-11 items-center px-4 font-semibold transition-colors after:absolute after:inset-x-4 after:bottom-1 after:h-0.5 after:rounded-full"
            >
              {label}
            </Link>
          ))}
          <Button asChild className="ml-3">
            <Link href="/reviewer/login">Reviewer Login</Link>
          </Button>
        </nav>
        <Sheet open={open} onOpenChange={setOpen}>
          <SheetTrigger asChild>
            <Button variant="ghost" size="icon" className="lg:hidden">
              <Menu aria-hidden="true" className="size-6" />
              <span className="sr-only">Open menu</span>
            </Button>
          </SheetTrigger>
          <SheetContent side="right" className="bg-card w-72 p-6">
            <SheetTitle>
              <Logo />
            </SheetTitle>
            <SheetDescription className="sr-only">Pages of this website</SheetDescription>
            <nav aria-label="Main" className="mt-4 flex flex-col gap-1">
              {[...LINKS, { href: "/reviewer/login", label: "Reviewer Login", pages: [] }].map(
                ({ href, label, pages }) => (
                  <Link
                    key={href}
                    href={href}
                    aria-current={current(pages)}
                    onClick={() => setOpen(false)}
                    className={cn(
                      "hover:bg-accent flex h-12 items-center rounded-lg px-4 font-semibold",
                      "aria-[current=page]:bg-primary aria-[current=page]:text-primary-foreground",
                    )}
                  >
                    {label}
                  </Link>
                ),
              )}
            </nav>
          </SheetContent>
        </Sheet>
      </div>
    </header>
  );
}
