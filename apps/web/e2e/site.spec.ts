import { expect, test } from "@playwright/test";

const PAGES = [
  "/", "/audit", "/audit?mode=groups", "/audit?mode=model", "/inspect",
  "/paper", "/paper/theory", "/paper/results", "/paper/detector", "/datasets",
  "/docs", "/install", "/about", "/legal/privacy", "/legal/terms", "/account",
];

test.describe("pages", () => {
  for (const path of PAGES) {
    test(`${path} renders without errors or horizontal overflow`, async ({ page }) => {
      const errors: string[] = [];
      page.on("pageerror", (e) => errors.push(e.message));
      page.on("console", (m) => m.type() === "error" && errors.push(m.text()));
      const res = await page.goto(path, { waitUntil: "networkidle" });
      expect(res?.status()).toBe(200);
      await expect(page.locator("h1").first()).toBeVisible();
      const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
      expect(overflow).toBeLessThanOrEqual(1);
      expect(errors).toEqual([]);
    });
  }

  test("old addresses redirect to their new pages", async ({ page }) => {
    for (const [from, to] of [["/research", "/paper"], ["/registry", "/datasets"], ["/developers", "/docs"]]) {
      await page.goto(from);
      await expect(page).toHaveURL(new RegExp(`${to}$`));
    }
  });

  test("unknown pages return 404", async ({ page }) => {
    const res = await page.goto("/no-such-page");
    expect(res?.status()).toBe(404);
  });
});

test("demo audit flags the same 29 of 75 test images as the Python reference", async ({ page }) => {
  test.setTimeout(240_000);
  await page.goto("/audit?demo=1");
  await expect(page.getByText(/test images \(38\.7%\) have a potential match in the training set/)).toBeVisible({ timeout: 200_000 });
  await expect(page.locator("main")).toContainText(/29\s*of\s*75/);
});

test("theory calculator matches Proposition 1", async ({ page }) => {
  await page.goto("/paper/theory");
  await expect(page.locator("main")).toContainText("99.9987%");
});

test("the app can be installed: manifest and service worker", async ({ request }) => {
  const m = await request.get("/manifest.webmanifest");
  expect(m.ok()).toBeTruthy();
  const j = await m.json();
  expect(j.display).toBe("standalone");
  expect(j.icons.length).toBeGreaterThan(0);
  const sw = await request.get("/sw.js");
  expect(sw.ok()).toBeTruthy();
});

test("inspector compares the sample pair", async ({ page }) => {
  await page.goto("/inspect");
  await expect(page.getByText(/structure/i).first()).toBeVisible();
});

test.describe("API", () => {
  test("health", async ({ request }) => {
    const r = await request.get("/api/v1/health");
    expect(r.ok()).toBeTruthy();
    expect((await r.json()).status).toBe("ok");
  });
  test("exposure needs no key", async ({ request }) => {
    const r = await request.get("/api/v1/exposure?photos=1000&copies=16&test_share=0.2");
    expect(r.ok()).toBeTruthy();
    expect((await r.json()).exposure).toBeGreaterThan(0.99);
  });
  test("compare rejects a missing key", async ({ request }) => {
    const r = await request.post("/api/v1/compare", { multipart: { a: "x", b: "y" } });
    expect(r.status()).toBe(401);
  });
});

test("paired gallery comparison switches between edit strengths", async ({ page }) => {
  await page.goto("/paper/results");
  const chart = page.locator("#paired");
  await expect(chart).toContainText("+55.45 pts");
  await chart.getByRole("button", { name: "Strong" }).click();
  await expect(chart).toContainText("+31.40 pts");
  await chart.getByRole("button", { name: "Weak" }).click();
  await expect(chart).toContainText("+48.87 pts");
});

test("replication changes the leader with exposure and neighbourhood size", async ({ page }) => {
  await page.goto("/paper/results");
  const panel = page.locator("#replication");
  await expect(panel).toContainText("SSCD leads by 5.50 points");
  await panel.getByRole("button", { name: "5 neighbours" }).click();
  await expect(panel).toContainText("DINOv2 leads by 10.47 points");
  await panel.getByRole("slider").press("Home");
  await expect(panel).toContainText("DINOv2 leads by 27.70 points");
});

test("research overview and model selection controls", async ({ page }) => {
  await page.goto("/paper");
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("Testing for image leakage");
  await expect(page.locator("main")).not.toContainText(/BibTeX|manuscript/i);
  await page.goto("/paper/results#selection");
  const panel = page.locator("#selection");
  await expect(panel).toContainText("29.20");
  await panel.getByLabel("Dataset").selectOption("Ridge gourd");
  await expect(panel).toContainText("1.42");
  await panel.getByLabel("Validation images with copies").selectOption("50");
  await expect(panel).toContainText("1.75");
});

test("external benchmark and dataset-specific selection losses", async ({ page }) => {
  await page.goto("/paper/results#replication");
  const graph = page.locator("#replication");
  await graph.getByRole("button", { name: /EuroSAT/ }).click();
  await expect(graph.locator("dd").first()).toHaveText("99.00%");
  await graph.getByRole("slider").press("Home");
  await expect(graph.locator("dd").first()).toHaveText("82.37%");
  const choice = page.locator("#selection");
  await choice.getByLabel("Dataset").selectOption("EuroSAT");
  await expect(choice).toContainText("0.00");
  expect((await page.request.get("/benchmark-results.csv")).status()).toBe(200);
});

test("comparison separates test accuracy from validation scores", async ({ page }) => {
  await page.goto("/paper/results#crossover");
  const section = page.locator("#crossover");
  await expect(section).toContainText("9.61 points");
  await expect(section).toContainText("0.25 points");
  await section.getByRole("button", { name: "CNN checkpoints" }).click();
  await expect(section).toContainText("0.94 points");
  await expect(section).toContainText("0.74 points");
  await section.getByRole("button", { name: "All candidates" }).click();
  await expect(section).toContainText("9.61 points");
  expect((await page.request.get("/validation-comparison.csv")).status()).toBe(200);
});

test("transfer study separates feature selection and fine-tuning", async ({ page }) => {
  await page.goto("/paper/results#transfer");
  const section = page.locator("#transfer");
  await expect(section).toContainText("Fashion-MNIST");
  await expect(section).toContainText("+4.63");
  await section.getByRole("button", { name: "Small models" }).click();
  await expect(section).toContainText("MLP-Mixer");
  await section.getByRole("button", { name: "Fine-tuned ViT" }).click();
  await expect(section).toContainText("SVHN");
  await expect(section).toContainText("Flowers");
  await expect(section).not.toContainText("Fashion-MNIST");
  await expect(section).toContainText("12 blocks");
  expect((await page.request.get("/transfer-results.csv")).status()).toBe(200);
});

test("exposure explorer keeps the clean reference and separates model pools", async ({ page }) => {
  await page.goto("/paper/results#exposure");
  const lab = page.locator("#exposure");
  await expect(lab).toContainText("5.80 pp");
  const range = lab.getByRole("slider");
  await range.press("End");
  await expect(lab).toContainText("9.61 pp");
  await lab.getByRole("button", {name: "CNN checkpoints"}).click();
  await expect(lab).toContainText("−0.94 pp");
  await lab.getByRole("button", {name: "ResNet + MobileNet"}).click();
  await expect(lab).toContainText("16.15 pp");
  await range.press("Home");
  await expect(lab).toContainText("0.00 pp");
  const result = await page.request.get("/exposure.csv");
  expect((await result.text()).trim().split("\n")).toHaveLength(28);
});

test("object folds respond to model selection", async ({ page }) => {
  await page.goto("/paper/results#objects");
  const study = page.locator("#objects");
  await expect(study.getByText("0.57 points", { exact: true })).toBeVisible();
  await expect(study.locator("tbody tr")).toHaveCount(5);
  await study.getByRole("button", {name: "Cross-entropy"}).click();
  await expect(study.getByRole("button", {name: "Cross-entropy"})).toHaveAttribute("aria-pressed", "true");
  expect((await page.request.get("/object-folds.csv")).status()).toBe(200);
});
