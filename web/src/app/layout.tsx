import type { Metadata } from "next";
import { Plus_Jakarta_Sans } from "next/font/google";
import type { ReactNode } from "react";
import "./globals.css";

const jakarta = Plus_Jakarta_Sans({ subsets: ["latin"], variable: "--font-jakarta" });

export const metadata: Metadata = {
  title: { default: "RaahSathi", template: "%s | RaahSathi" },
  description: "Find local bus routes in Karachi. Search in English or Roman Urdu.",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en" className={jakarta.variable}>
      <body className="flex min-h-dvh flex-col font-sans">
        <a
          href="#content"
          className="bg-secondary text-secondary-foreground sr-only z-50 p-3 focus:not-sr-only focus:absolute"
        >
          Skip to content
        </a>
        {children}
      </body>
    </html>
  );
}
