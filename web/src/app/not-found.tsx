import Link from "next/link";
import { Logo } from "@/components/brand/Logo";
import { Button } from "@/components/ui/button";

export default function NotFound() {
  return (
    <main
      id="content"
      className="mx-auto flex w-full max-w-xl flex-col items-center gap-6 px-4 py-20 text-center"
    >
      <Logo />
      <h1 className="text-3xl font-extrabold">This page was not found</h1>
      <Button asChild>
        <Link href="/">Go to the home page</Link>
      </Button>
    </main>
  );
}
