import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { a11yViolations } from "../test/axe";
import { PlaceholderPage } from "./PlaceholderPage";

describe("PlaceholderPage", () => {
  it("has one heading and a main landmark, with no accessibility violations", async () => {
    const { container } = render(<PlaceholderPage />);
    expect(screen.getByRole("heading", { level: 1, name: "fig" })).toBeInTheDocument();
    expect(screen.getByRole("main")).toBeInTheDocument();
    expect(await a11yViolations(container)).toEqual([]);
  });
});
