"use client";

import { cn } from "cn";
import { MapPin } from "lucide-react";
import { useEffect, useId, useState, type KeyboardEvent } from "react";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useApi, withQuery } from "@/lib/api";

export interface StopChoice {
  text: string;
  /** The exact stop name, once the passenger has picked one from the list. */
  stop: string | null;
}

interface Props {
  label: string;
  value: StopChoice;
  onChange: (value: StopChoice) => void;
  placeholder?: string;
  hint?: string;
  optional?: boolean;
  /** Put the label inside the box, as in the search on the home page. */
  boxed?: boolean;
  required?: boolean;
}

const TYPING_PAUSE_MS = 150;

/** A text field that offers real stop names while typing. */
export function StopField({
  label,
  value,
  onChange,
  placeholder,
  hint,
  required,
  optional,
  boxed,
}: Props) {
  const id = useId();
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(-1);
  const [asked, setAsked] = useState("");

  useEffect(() => {
    const timer = setTimeout(() => setAsked(value.text.trim()), TYPING_PAUSE_MS);
    return () => clearTimeout(timer);
  }, [value.text]);

  const wanted = open && !value.stop && asked.length >= 2;
  const { data } = useApi<{ stops: string[] }>(
    wanted ? { path: withQuery("/api/stops/suggest", { q: asked }) } : null,
  );
  const stops = (wanted && data?.stops) || [];
  const shown = stops.length > 0;

  function choose(stop: string) {
    onChange({ text: stop, stop });
    setOpen(false);
    setActive(-1);
  }

  function onKeyDown(event: KeyboardEvent) {
    if (event.key === "Escape") {
      setOpen(false);
      setActive(-1);
    } else if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      event.preventDefault();
      if (!shown) return setOpen(true);
      const step = event.key === "ArrowDown" ? 1 : -1;
      setActive((n) =>
        n < 0 && step < 0 ? stops.length - 1 : (n + step + stops.length) % stops.length,
      );
    } else if (event.key === "Enter" && shown && stops[active]) {
      event.preventDefault(); // choose the stop instead of sending the form
      choose(stops[active]);
    }
  }

  return (
    <div className={cn("relative", !boxed && "space-y-2")}>
      <Label
        htmlFor={id}
        className={
          boxed
            ? "pointer-events-none absolute top-2.5 left-12 z-1 text-sm font-semibold"
            : "text-base font-semibold"
        }
      >
        {label}
        {optional && <span className="text-muted-foreground font-normal">(Optional)</span>}
      </Label>
      {boxed && (
        <MapPin
          aria-hidden="true"
          className="fill-primary text-card absolute top-1/2 left-3 z-1 size-7 -translate-y-1/2"
        />
      )}
      <Input
        id={id}
        type="text"
        role="combobox"
        className={boxed ? "h-16 pt-6 pl-12" : undefined}
        autoComplete="off"
        autoCapitalize="off"
        spellCheck={false}
        maxLength={100}
        required={required}
        placeholder={placeholder}
        value={value.text}
        aria-expanded={shown}
        aria-controls={`${id}-list`}
        aria-autocomplete="list"
        aria-activedescendant={shown && active >= 0 ? `${id}-${active}` : undefined}
        aria-describedby={hint ? `${id}-hint` : undefined}
        onChange={(event) => {
          onChange({ text: event.target.value, stop: null });
          setOpen(true);
          setActive(-1);
        }}
        onFocus={() => setOpen(true)}
        onBlur={() => setOpen(false)}
        onKeyDown={onKeyDown}
      />
      {hint && (
        <p id={`${id}-hint`} className="text-muted-foreground text-sm">
          {hint}
        </p>
      )}
      <ul
        id={`${id}-list`}
        role="listbox"
        aria-label="Stops"
        hidden={!shown}
        className="bg-popover text-popover-foreground absolute inset-x-0 top-full z-30 mt-1 max-h-72 overflow-y-auto rounded-lg border p-1 shadow-lg"
      >
        {stops.map((stop, index) => (
          <li
            key={stop}
            id={`${id}-${index}`}
            role="option"
            aria-selected={index === active}
            className="aria-selected:bg-primary aria-selected:text-primary-foreground hover:bg-accent hover:text-accent-foreground flex min-h-11 cursor-pointer items-center rounded-md px-3 py-2"
            onMouseDown={(event) => event.preventDefault()} // keep the focus in the field
            onClick={() => choose(stop)}
          >
            {stop}
          </li>
        ))}
      </ul>
    </div>
  );
}
