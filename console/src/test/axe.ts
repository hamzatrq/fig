import axe from "axe-core";

/** WCAG 2.1 A and AA violations in a rendered container (I-501). Colour contrast needs a real browser. */
export async function a11yViolations(container: Element): Promise<axe.Result[]> {
  const results = await axe.run(container, {
    runOnly: { type: "tag", values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"] },
    rules: { "color-contrast": { enabled: false } },
  });
  return results.violations;
}
