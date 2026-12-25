import type { ReactNode } from "react";
import { Navbar } from "@/components/layout/Navbar";

export default function PassengerLayout({ children }: { children: ReactNode }) {
  return (
    <>
      <Navbar />
      <main id="content" className="flex-1">
        {children}
      </main>
      <footer className="bg-secondary text-secondary-foreground">
        <p className="mx-auto max-w-6xl px-4 py-6 text-sm sm:px-6">
          Routes come from a dataset. A route being listed does not show that the bus is running
          today.
        </p>
      </footer>
    </>
  );
}
