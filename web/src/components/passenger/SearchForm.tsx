"use client";

import { ArrowLeftRight, Search } from "lucide-react";
import { useState, type FormEvent } from "react";
import { StopField, type StopChoice } from "@/components/shared/StopField";
import { Button } from "@/components/ui/button";
import type { SearchValues } from "@/lib/search";

interface Props {
  initial?: SearchValues;
  onSearch: (values: SearchValues) => void;
}

export function SearchForm({ initial = {}, onSearch }: Props) {
  const [origin, setOrigin] = useState<StopChoice>({
    text: initial.originStop ?? initial.origin ?? "",
    stop: initial.originStop ?? null,
  });
  const [destination, setDestination] = useState<StopChoice>({
    text: initial.destinationStop ?? initial.destination ?? "",
    stop: initial.destinationStop ?? null,
  });

  function submit(event: FormEvent) {
    event.preventDefault();
    onSearch({
      origin: origin.text.trim(),
      originStop: origin.stop ?? undefined,
      destination: destination.text.trim(),
      destinationStop: destination.stop ?? undefined,
    });
  }

  function swap() {
    setOrigin(destination);
    setDestination(origin);
  }

  return (
    <form onSubmit={submit} aria-label="Find a route" className="space-y-3">
      <div className="relative grid gap-3 sm:grid-cols-2 sm:gap-6">
        <StopField
          boxed
          label="From"
          placeholder="e.g. Malir Halt"
          value={origin}
          onChange={setOrigin}
          required
        />
        <StopField
          boxed
          label="To"
          placeholder="e.g. Tower"
          value={destination}
          onChange={setDestination}
          required
        />
        <Button
          type="button"
          variant="outline"
          size="icon"
          onClick={swap}
          className="bg-accent absolute top-1/2 right-4 z-10 -translate-y-1/2 rounded-full sm:right-1/2 sm:translate-x-1/2"
        >
          <ArrowLeftRight aria-hidden="true" className="rotate-90 sm:rotate-0" />
          <span className="sr-only">Swap From and To</span>
        </Button>
      </div>
      <Button type="submit" size="lg" className="w-full">
        <Search aria-hidden="true" />
        Find Routes
      </Button>
    </form>
  );
}
