"use client";

import { CircleCheck, Flag, Send } from "lucide-react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useState, type FormEvent } from "react";
import { BusStopScene } from "@/components/brand/illustrations";
import { FormField } from "@/components/shared/FormField";
import { Failure } from "@/components/shared/Status";
import { StopField, type StopChoice } from "@/components/shared/StopField";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { NativeSelect, NativeSelectOption } from "@/components/ui/native-select";
import { Textarea } from "@/components/ui/textarea";
import { callApi, useApi, type ApiError } from "@/lib/api";
import type { RouteList } from "@/lib/types";
import { ISSUE_TYPES } from "@/lib/words";

export function ReportForm() {
  const params = useSearchParams();
  const routes = useApi<RouteList>({ path: "/api/routes" });
  const [route, setRoute] = useState(params.get("route") ?? "");
  const [stop, setStop] = useState<StopChoice>({
    text: params.get("stop") ?? "",
    stop: params.get("stop"),
  });
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<ApiError>();
  const [reference, setReference] = useState<string>();

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setSending(true);
    setError(undefined);
    try {
      const receipt = await callApi<{ feedback_id: string }>({
        path: "/api/feedback",
        method: "POST",
        body: {
          issue_type: form.get("issue"),
          route_id: route || null,
          stop_name: stop.stop ?? (stop.text.trim() || null),
          description: form.get("description"),
          suggested_correction: String(form.get("correction")).trim() || null,
        },
      });
      setReference(receipt.feedback_id);
    } catch (failure) {
      setError(failure as ApiError);
    } finally {
      setSending(false);
    }
  }

  if (reference) {
    return (
      <div className="mx-auto max-w-2xl px-4 py-16">
        <div role="status" className="panel flex flex-col items-center gap-4 p-8 text-center">
          <CircleCheck aria-hidden="true" className="text-success size-16" />
          <h1 className="text-secondary text-3xl font-extrabold">Thank you, report received</h1>
          <p>A reviewer will look at it. Routes do not change because of a report.</p>
          <p>
            Reference ID: <code className="font-bold break-all">{reference}</code>
          </p>
          <Button asChild>
            <Link href="/">Back to Home</Link>
          </Button>
        </div>
      </div>
    );
  }

  const known = routes.data?.routes ?? [];
  return (
    <div className="mx-auto grid max-w-6xl items-center gap-10 px-4 py-8 sm:px-6 lg:grid-cols-[3fr_2fr]">
      <form onSubmit={submit} className="panel space-y-5 p-5 sm:p-8">
        <div>
          <h1 className="text-secondary flex items-center gap-3 text-3xl font-extrabold">
            <Flag aria-hidden="true" className="fill-current" />
            Report an Issue
          </h1>
          <p className="mt-2">
            Help us keep the information accurate. Please do not write your name, phone number or
            other personal details.
          </p>
        </div>
        <FormField id="issue" label="Issue Category">
          <NativeSelect id="issue" name="issue" required defaultValue="">
            <NativeSelectOption value="" disabled>
              Select Category
            </NativeSelectOption>
            {Object.entries(ISSUE_TYPES).map(([value, words]) => (
              <NativeSelectOption key={value} value={value}>
                {words}
              </NativeSelectOption>
            ))}
          </NativeSelect>
        </FormField>
        <div className="grid gap-5 sm:grid-cols-2">
          <FormField id="route" label="Route" optional>
            <NativeSelect
              id="route"
              value={route}
              onChange={(event) => setRoute(event.target.value)}
            >
              <NativeSelectOption value="">Select Route</NativeSelectOption>
              {/* Keep a linked route selected while the list is still loading. */}
              {route && !known.some((item) => item.route_id === route) && (
                <NativeSelectOption>{route}</NativeSelectOption>
              )}
              {known.map((item) => (
                <NativeSelectOption key={item.route_id} value={item.route_id}>
                  {item.route_id} ({item.category})
                </NativeSelectOption>
              ))}
            </NativeSelect>
          </FormField>
          <StopField
            label="Stop"
            optional
            placeholder="Type to select a stop"
            value={stop}
            onChange={setStop}
          />
        </div>
        <FormField id="description" label="Description">
          <Textarea
            id="description"
            name="description"
            rows={4}
            maxLength={1000}
            required
            placeholder="Describe the issue in detail"
          />
        </FormField>
        <FormField id="correction" label="Suggested Correction" optional>
          <Input
            id="correction"
            name="correction"
            maxLength={200}
            placeholder="e.g. Correct stop name or route"
          />
        </FormField>
        {error && <Failure error={error} />}
        <Button type="submit" size="lg" className="w-full" disabled={sending}>
          <Send aria-hidden="true" />
          {sending ? "Sending…" : "Submit Report"}
        </Button>
      </form>
      <BusStopScene className="hidden w-full lg:block" />
    </div>
  );
}
