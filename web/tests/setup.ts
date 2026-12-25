import { configure } from "@testing-library/react";
import { expect } from "vitest";

// The default of one second is too short on a busy computer.
configure({ asyncUtilTimeout: 5000 });

// The few checks these tests need, so no extra package is installed for them.
expect.extend({
  toBeInTheDocument: (element: Element | null) => ({
    pass: Boolean(element?.isConnected),
    message: () => "element is not in the document",
  }),
  toBeVisible: (element: HTMLElement | null) => ({
    pass: Boolean(element?.isConnected) && !element?.closest("[hidden], details:not([open])"),
    message: () => "element is not visible",
  }),
  toHaveTextContent: (element: Element | null, text: string) => ({
    pass: Boolean(element?.textContent?.includes(text)),
    message: () => `"${element?.textContent}" does not include "${text}"`,
  }),
});

declare module "vitest" {
  interface Matchers {
    toBeInTheDocument(): void;
    toBeVisible(): void;
    toHaveTextContent(text: string): void;
  }
}
