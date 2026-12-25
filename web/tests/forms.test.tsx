import { cleanup, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { useState } from "react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { ReportForm } from "@/components/passenger/ReportForm";
import { ResultsPage } from "@/components/passenger/ResultsPage";
import { SearchForm } from "@/components/passenger/SearchForm";
import { DashboardShell } from "@/components/reviewer/DashboardShell";
import { StopField, type StopChoice } from "@/components/shared/StopField";

const push = vi.fn();
const replace = vi.fn();
const router = { push, replace };
let address = "";
vi.mock("next/navigation", () => ({
  useRouter: () => router,
  usePathname: () => "/reviewer/pending",
  useSearchParams: () => new URLSearchParams(address),
}));

type Answer = { status?: number; body?: unknown };
let answers: Record<string, Answer | (() => Answer)>;
const sent: { path: string; body: unknown }[] = [];

beforeEach(() => {
  address = "";
  answers = {};
  sent.length = 0;
  push.mockReset();
  replace.mockReset();
  vi.stubGlobal("fetch", async (url: string, init: RequestInit) => {
    const path = url.split("?")[0]!;
    sent.push({ path: url, body: init.body ? JSON.parse(String(init.body)) : undefined });
    const found = answers[path];
    if (!found) throw new TypeError("no connection");
    const { status = 200, body } = typeof found === "function" ? found() : found;
    return new Response(status === 204 ? null : JSON.stringify(body), { status });
  });
});
afterEach(cleanup);

function Field({ onChoice }: { onChoice: (value: StopChoice) => void }) {
  const [value, setValue] = useState<StopChoice>({ text: "", stop: null });
  onChoice(value);
  return <StopField label="Stop" value={value} onChange={setValue} />;
}

test("a stop can be chosen with the keyboard, and typing again undoes the choice", async () => {
  answers["/api/stops/suggest"] = { body: { stops: ["Tower", "Tower Market"] } };
  const onChoice = vi.fn();
  render(<Field onChoice={onChoice} />);
  const field = screen.getByRole("combobox", { name: "Stop" });
  await userEvent.type(field, "tow");
  expect(await screen.findAllByRole("option")).toHaveLength(2);
  await userEvent.keyboard("{ArrowDown}{ArrowDown}");
  const active = screen.getByRole("option", { selected: true });
  expect(active).toHaveTextContent("Tower Market");
  expect(field.getAttribute("aria-activedescendant")).toBe(active.id);
  await userEvent.keyboard("{Enter}");
  expect(onChoice).toHaveBeenLastCalledWith({ text: "Tower Market", stop: "Tower Market" });
  expect(screen.queryAllByRole("option")).toHaveLength(0);
  await userEvent.type(field, "x");
  expect(onChoice).toHaveBeenLastCalledWith({ text: "Tower Marketx", stop: null });
});

test("Escape closes the list and keeps the text", async () => {
  answers["/api/stops/suggest"] = { body: { stops: ["Tower"] } };
  render(<Field onChoice={() => {}} />);
  const field = screen.getByRole("combobox") as HTMLInputElement;
  await userEvent.type(field, "tow");
  await screen.findByRole("option");
  await userEvent.keyboard("{Escape}");
  expect(screen.queryByRole("option")).toBeNull();
  expect(field.value).toBe("tow");
});

test("a search puts the typed words in the address", async () => {
  render(<ResultsPage />);
  await userEvent.type(screen.getByRole("combobox", { name: "From" }), "tower");
  await userEvent.type(screen.getByRole("combobox", { name: "To" }), "saddar{Enter}");
  expect(push).toHaveBeenCalledWith("/results?from=tower&to=saddar");
});

test("a failed search can be tried again", async () => {
  address = "from=tower&to=saddar";
  render(<ResultsPage />);
  expect(await screen.findByRole("alert")).toHaveTextContent("The server did not answer");
  answers["/api/journeys/search"] = {
    body: {
      status: "no_route",
      direction_policy: "listed_order",
      journeys: [],
      origin: { stop_name: "Tower", alternatives: [], candidates: [] },
      destination: { stop_name: "Saddar", alternatives: [], candidates: [] },
    },
  };
  await userEvent.click(screen.getByRole("button", { name: "Try again" }));
  expect(await screen.findByText("No route found")).toBeInTheDocument();
});

test("a refused report explains why and keeps what was written", async () => {
  address = "route=W-11";
  answers["/api/routes"] = { body: { routes: [{ route_id: "W-11", category: "Mini Bus" }] } };
  answers["/api/feedback"] = {
    status: 422,
    body: { detail: "Name the stop this report is about" },
  };
  render(<ReportForm />);
  await userEvent.selectOptions(screen.getByLabelText("Issue Category"), "Stop name is wrong");
  await userEvent.type(screen.getByLabelText("Description"), "Naam ghalat");
  await userEvent.click(screen.getByRole("button", { name: "Submit Report" }));
  expect(await screen.findByRole("alert")).toHaveTextContent("Choose a stop");
  expect(sent.at(-1)?.body).toEqual({
    issue_type: "incorrect_stop_name",
    route_id: "W-11",
    stop_name: null,
    description: "Naam ghalat",
    suggested_correction: null,
  });
  expect((screen.getByLabelText("Description") as HTMLTextAreaElement).value).toBe("Naam ghalat");
});

test("swapping exchanges both stops", async () => {
  const onSearch = vi.fn();
  render(<SearchForm initial={{ originStop: "Tower", destination: "sad" }} onSearch={onSearch} />);
  await userEvent.click(screen.getByRole("button", { name: "Swap From and To" }));
  await userEvent.click(screen.getByRole("button", { name: "Find Routes" }));
  expect(onSearch).toHaveBeenCalledWith({
    origin: "sad",
    originStop: undefined,
    destination: "Tower",
    destinationStop: "Tower",
  });
});

test("the dashboard shows nothing before a login and leads to the login page", async () => {
  answers["/api/admin/feedback"] = { status: 401, body: { detail: "Please log in" } };
  render(<DashboardShell>secret reports</DashboardShell>);
  await waitFor(() =>
    expect(replace).toHaveBeenCalledWith("/reviewer/login?next=%2Freviewer%2Fpending"),
  );
  expect(screen.queryByText("secret reports")).toBeNull();
});

test("an account that is not a reviewer sees only a refusal", async () => {
  answers["/api/admin/feedback"] = {
    status: 403,
    body: { detail: "This account may not review reports" },
  };
  render(<DashboardShell>secret reports</DashboardShell>);
  expect(await screen.findByRole("alert")).toHaveTextContent("not allowed to review");
  expect(screen.queryByText("secret reports")).toBeNull();
});
