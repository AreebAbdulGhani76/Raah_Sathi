import { cn } from "cn";

export function BusMark({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 40 40" aria-hidden="true" className={cn("size-9", className)}>
      <path
        fill="currentColor"
        fillRule="evenodd"
        d="M12 3h16a7 7 0 0 1 7 7v3h1a2 2 0 0 1 2 2v6a2 2 0 0 1-2 2h-1v7a4 4 0 0 1-3 3.9V36a2 2 0 0 1-2 2h-2a2 2 0 0 1-2-2v-2H14v2a2 2 0 0 1-2 2h-2a2 2 0 0 1-2-2v-2.1A4 4 0 0 1 5 30v-7H4a2 2 0 0 1-2-2v-6a2 2 0 0 1 2-2h1v-3a7 7 0 0 1 7-7Zm2.500 3.500a1.500 1.500 0 0 0 0 3h11a1.500 1.500 0 0 0 0-3h-11ZM11 13a2 2 0 0 0-2 2v6a2 2 0 0 0 2 2h18a2 2 0 0 0 2-2v-6a2 2 0 0 0-2-2H11Zm.500 13a2.200 2.200 0 1 0 0 4.400 2.200 2.200 0 0 0 0-4.400Zm17 0a2.200 2.200 0 1 0 0 4.400 2.200 2.200 0 0 0 0-4.400Z"
      />
    </svg>
  );
}

export function Logo({ className, markClassName }: { className?: string; markClassName?: string }) {
  return (
    <span className={cn("text-secondary flex items-center gap-2.5 text-xl font-bold", className)}>
      <BusMark className={cn("text-primary", markClassName)} />
      RaahSathi
    </span>
  );
}
