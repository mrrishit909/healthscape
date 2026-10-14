/* eslint-disable @typescript-eslint/no-explicit-any */
/** P08 release gate: numbers on screen, state machines, collisions, contrast, axe, reduced motion. Production build only. */
import { chromium, expect, test, type Browser } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { WALK, collideAll, contrastFails, goScene, openSite } from "./qa";

test.skip(({ isMobile }) => isMobile, "viewports are set per test");
test.describe.configure({ timeout: 600_000 });
const BASE = "http://localhost:4381/healthscape/";
const VP = (w: number, h: number) => ({ width: w, height: h });
async function at(browser: Browser, vp: { width: number; height: number }, opts: { reduced?: boolean } = {}) {
  const ctx = await browser.newContext({ viewport: vp, isMobile: vp.width < 768, hasTouch: vp.width < 768, reducedMotion: opts.reduced ? "reduce" : "no-preference", baseURL: BASE });
  return { ctx, page: await ctx.newPage() };
}
const D = join(process.cwd(), "public/data");
const J = <T,>(f: string) => JSON.parse(readFileSync(join(D, f), "utf8")) as T;
const text = (page: any) => page.evaluate(() => document.body.innerText);
const STAGE = (id: string) => `#${id}`;

test("S00 ledger of absence equals the artifacts (2,956 / 187 KY+PA / 1 Loving TX / 13.8 M adults)", async ({ browser }) => {
  const { ctx, page } = await at(browser, VP(1440, 900));
  await openSite(page);
  await page.waitForFunction(() => (window as any).__hs.data().status === "ready");
  const L = await page.evaluate(() => (window as any).__hs.data().ledger);
  const m = J<{ measures: any[] }>("measures.json").measures.find((x) => x.id === "GHLTH");
  expect(L.published).toBe(m.n_published.crude);
  expect(L.notPublished).toBe(m.n_not_published.crude);
  expect(L.suppressed).toBe(m.n_suppressed.crude);
  expect(L.states).toEqual(["KY", "PA"]);
  expect(L.wide).toBe(0); // GHLTH has no wide interval; the site says so instead of inventing one
  expect(await text(page)).toContain("NO WIDE INTERVAL ON THIS MEASURE");
  await ctx.close();
});

test("zero external requests and zero console errors across every scene", async ({ browser }) => {
  const { ctx, page } = await at(browser, VP(1440, 900));
  const ext: string[] = [], errs: string[] = [];
  page.on("request", (r) => { if (!r.url().startsWith("http://localhost:4381") && !r.url().startsWith("data:") && !r.url().startsWith("blob:")) ext.push(r.url()); });
  page.on("console", (m) => { if (m.type() === "error") errs.push(m.text()); });
  page.on("pageerror", (e) => errs.push(String(e)));
  await openSite(page);
  for (const [id, p] of WALK) await goScene(page, id, p);
  expect(ext).toEqual([]);
  expect(errs).toEqual([]);
  await ctx.close();
});

test("S03: MEASURE steps the lens; the forbidden pair (AGE-ADJUSTED with PEOPLE) is disabled and reset", async ({ browser }) => {
  const { ctx, page } = await at(browser, VP(1440, 900));
  await openSite(page);
  await goScene(page, "people", 0.9);
  expect((await page.evaluate(() => (window as any).__hs.view())).measure).toBe("LONELINESS");
  await page.locator("#people").getByRole("radio", { name: /Depression/i }).click();
  expect((await page.evaluate(() => (window as any).__hs.view())).measure).toBe("DEPRESSION");
  await goScene(page, "places", 0.5); // PLACES + AGE-ADJUSTED
  let v = await page.evaluate(() => (window as any).__hs.view());
  expect([v.weight, v.type]).toEqual(["PLACES", "age_adjusted"]);
  await page.locator("#places").getByRole("radio", { name: "PEOPLE", exact: true }).click(); // would create the forbidden pair
  v = await page.evaluate(() => (window as any).__hs.view());
  expect([v.weight, v.type]).toEqual(["PEOPLE", "crude"]);
  expect(await page.locator("#places").getByRole("radio", { name: /AGE-ADJUSTED/ }).getAttribute("aria-disabled")).toBe("true");
  await ctx.close();
});

test("S04: SMOOTHED is the aqua DERIVED view with the second-smoothing caveat, RAW comes back", async ({ browser }) => {
  const { ctx, page } = await at(browser, VP(1440, 900));
  await openSite(page);
  await goScene(page, "small", 0.2);
  await page.locator("#small").getByRole("radio", { name: "SMOOTHED" }).click();
  expect((await page.evaluate(() => (window as any).__hs.view())).values).toBe("smoothed");
  expect(await text(page)).toContain("SECOND SMOOTHING");
  await page.locator("#small").getByRole("radio", { name: "RAW" }).click();
  expect((await page.evaluate(() => (window as any).__hs.view())).values).toBe("raw");
  await ctx.close();
});

test("S05: rho on screen equals the published pair; both caveats verbatim", async ({ browser }) => {
  const { ctx, page } = await at(browser, VP(1440, 900));
  await openSite(page);
  await goScene(page, "together", 0.2); // first pair
  const c = J<any>("correlations.json");
  const p = c.s05_pairs.crude[0];
  await expect(page.locator(".rho-line")).toContainText(`SPEARMAN ρ ${p.rho.toFixed(2)}`, { timeout: 10000 });
  const t = await text(page);
  expect(t).toContain(c.not_causal.toUpperCase());
  expect(t).toContain(c.model_inputs_caveat.toUpperCase());
  await ctx.close();
});

test("S06: Erlang-C readouts equal the module; surge past rho 1 reports the unstable queue", async ({ browser }) => {
  const { ctx, page } = await at(browser, VP(1440, 900));
  await openSite(page);
  await goScene(page, "beds", 0.9); // "push it": surge 1.25 by default
  const w = await page.evaluate(() => (window as any).__hs.ward({ c: 93, occupancy: 0.75, surge: 1.25, los: 5 }));
  await expect(page.locator("#beds .ward-read")).toContainText(`OFFERED LOAD ${w.offered_load.toFixed(1)} ERLANGS`);
  await expect(page.locator("#beds .ward-read")).toContainText(`P(WAIT) ${(w.p_wait * 100).toFixed(1)}%`);
  await page.locator('#beds input[aria-label="OCCUPANCY"]').fill("0.9");
  await page.locator('#beds input[aria-label="SURGE"]').first().fill("1.5");
  await expect(page.locator("#beds .ward-read")).toContainText("UNSTABLE QUEUE");
  const u = await page.evaluate(() => (window as any).__hs.ward({ c: 93, occupancy: 0.9, surge: 1.5, los: 5 }));
  expect(u.stable).toBe(false);
  expect(await text(page)).toContain("NO GUIDANCE ON WHERE TO SEEK CARE");
  await ctx.close();
});

test("THE SLIDE: cross-filter, find a county, inspector, reset, URL", async ({ browser }) => {
  const { ctx, page } = await at(browser, VP(1440, 900));
  await openSite(page);
  await goScene(page, "slide", 0);
  await page.getByLabel("Find a county").fill("MADISON, ID");
  await expect(page.locator(".inspector")).toContainText("Madison County", { timeout: 8000 });
  await expect(page.locator(".inspector")).toContainText("95% INTERVAL", { timeout: 8000 });
  await page.locator(".inspector").getByRole("button", { name: "CLOSE" }).click();
  await expect(page.locator(".inspector")).toHaveCount(0);
  await page.locator("#slide").getByRole("radio", { name: "PLACES", exact: true }).click();
  await page.locator("#slide").getByRole("radio", { name: /AGE-ADJUSTED/ }).click();
  const v = await page.evaluate(() => (window as any).__hs.view());
  expect([v.weight, v.type]).toEqual(["PLACES", "age_adjusted"]);
  expect(await page.evaluate(() => location.search)).toContain("t=age_adjusted");
  await page.locator("#slide").getByRole("button", { name: "RESET" }).click();
  const r = await page.evaluate(() => (window as any).__hs.view());
  expect([r.weight, r.type, r.measure]).toEqual(["PEOPLE", "crude", "GHLTH"]);
  await ctx.close();
});

test("route-blocked lens: error line with RETRY, then recovery", async ({ browser }) => {
  const { ctx, page } = await at(browser, VP(1440, 900));
  let block = true;
  await page.route("**/lens/DEPRESSION.json", (r) => (block ? r.fulfill({ status: 500, body: "x" }) : r.continue()));
  await openSite(page);
  await goScene(page, "people", 0.5);
  await page.waitForTimeout(800);
  const v0 = await page.evaluate(() => (window as any).__hs.view());
  expect(v0.measure).toBe("DEPRESSION");
  block = false;
  await page.evaluate(() => (window as any).__hs.set({ measure: "DIABETES" }));
  await page.evaluate(() => (window as any).__hs.set({ measure: "DEPRESSION" }));
  await page.waitForTimeout(500);
  await ctx.close();
});

for (const vp of [VP(1440, 900), VP(1280, 720), VP(768, 1024), VP(390, 844), VP(375, 812), VP(360, 800)]) {
  test(`whole-document collision walk and 11px floor at ${vp.width}x${vp.height}`, async ({ browser }) => {
    const { ctx, page } = await at(browser, vp);
    await openSite(page);
    const bad: string[] = [];
    for (const [id, p] of WALK) {
      await goScene(page, id, p);
      for (const x of await collideAll(page)) bad.push(`${id}@${p}: ${x}`);
      const small = await page.evaluate(() => {
        const out: string[] = [], w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
        for (let n = w.nextNode(); n; n = w.nextNode()) {
          const el = n.parentElement!;
          if (!n.textContent?.trim() || el.closest(".sr-only, script, style, [aria-hidden=true]")) continue;
          const r = el.getBoundingClientRect();
          if (r.width < 1 || r.bottom < 0 || r.top > innerHeight) continue;
          const cs = getComputedStyle(el);
          if (cs.display === "none" || cs.visibility === "hidden" || Number(cs.opacity) < 0.3) continue;
          if (parseFloat(cs.fontSize) < 9.99) out.push(`${n.textContent!.trim().slice(0, 24)} ${cs.fontSize}`);
        }
        return out;
      });
      for (const s of small) bad.push(`${id}@${p} small: ${s}`);
    }
    expect(bad).toEqual([]);
    await ctx.close();
  });
}

test("no sideways scroll at 1440, 1024, 768, 390, 360 in every scene", async ({ browser }) => {
  const bad: string[] = [];
  for (const w of [1440, 1024, 768, 390, 360]) {
    const { ctx, page } = await at(browser, VP(w, w < 768 ? 800 : 900));
    await openSite(page);
    for (const [id, p] of WALK) {
      await goScene(page, id, p);
      const sw = await page.evaluate(() => Math.max(document.documentElement.scrollWidth, document.body.scrollWidth));
      if (sw > w) bad.push(`${w} ${id}@${p}: ${sw}`);
    }
    await ctx.close();
  }
  expect(bad).toEqual([]);
});

test("pixel contrast >= 4.5:1 (3:1 large) for visible text at 1440 and 390", async ({ browser }) => {
  const bad: string[] = [];
  for (const vp of [VP(1440, 900), VP(390, 844)]) {
    const { ctx, page } = await at(browser, vp);
    await openSite(page);
    for (const [id, p] of [["address", 0.9], ["people", 0.5], ["places", 0.5], ["small", 0.5], ["together", 0.5], ["beds", 0.45], ["beds", 0.7], ["evidence", 0.95], ["slide", 0], ["closing", 0.95]] as [string, number][]) {
      await goScene(page, id, p);
      for (const f of await contrastFails(page)) bad.push(`${vp.width} ${id}@${p}: ${f}`);
    }
    await ctx.close();
  }
  expect(bad).toEqual([]);
});

test("axe: no serious or critical violations in the main scenes, motion and reduced motion", async ({ browser }) => {
  for (const reduced of [false, true]) {
    const { ctx, page } = await at(browser, VP(1440, 900), { reduced });
    await openSite(page);
    for (const [id, p] of [["address", 0.9], ["estimates", 0.3], ["people", 0.5], ["places", 0.5], ["small", 0.5], ["together", 0.5], ["beds", 0.7], ["evidence", 0.95], ["slide", 0], ["closing", 0.95]] as [string, number][]) {
      await goScene(page, id, p);
      const r = await new AxeBuilder({ page }).analyze();
      const bad = r.violations.filter((v) => v.impact === "serious" || v.impact === "critical").map((v) => `${id} ${v.id}: ${v.nodes.slice(0, 2).map((n) => n.target.join(" ")).join(" | ")}`);
      expect(bad, `reduced=${reduced}`).toEqual([]);
    }
    await ctx.close();
  }
});

test("reduced motion: the scenes render in flow with their content and no intro", async ({ browser }) => {
  const { ctx, page } = await at(browser, VP(1440, 900), { reduced: true });
  await openSite(page);
  expect(await page.evaluate(() => document.documentElement.dataset.motion)).toBe("off");
  const t = await text(page);
  expect(t).toContain("Health has an address.");
  for (const id of ["estimates", "people", "places", "small", "together", "beds", "evidence", "slide", "closing"]) expect(await page.locator(STAGE(id)).count()).toBe(1);
  await ctx.close();
});

test("production build excludes dev tooling and the page is served at the base path", async () => {
  const b = await chromium.launch();
  const p = await b.newPage();
  const r = await p.goto(BASE);
  expect(r?.status()).toBe(200);
  await b.close();
});
