import { expect, test } from "@playwright/test";

const field = (page) => page.getByLabel("Search the collection");
const results = (page) => page.locator("ol > li");
const number = (text) => parseFloat(text.replaceAll(",", ""));
const stageReady = (page) => page.waitForSelector("[data-stage=ready]", { state: "attached" });

/** Every test also fails on an error in the browser console. */
let problems;
test.beforeEach(({ page }) => {
  problems = [];
  page.on("pageerror", (error) => problems.push(error.message));
  page.on("console", (message) => message.type() === "error" && !message.text().includes("Failed to load resource") && problems.push(message.text()));
});
test.afterEach(() => expect(problems).toEqual([]));

test("an empty search is explained and not sent", async ({ page }) => {
  let searches = 0;
  page.on("request", (request) => (searches += request.url().includes("/api/search") ? 1 : 0));
  await page.goto("/");
  await expect(field(page)).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(page.getByRole("alert")).toHaveText("Type a word to search for.");
  expect(searches).toBe(0);
});

test("the home page shows the figures without scrolling", async ({ page }) => {
  for (const size of [[1440, 900], [1280, 620], [390, 844]]) {
    await page.setViewportSize({ width: size[0], height: size[1] });
    await page.goto("/");
    await expect(page.getByLabel("System figures")).toBeInViewport({ ratio: 1 });
  }
});

test("a suggested word is added to the words before it", async ({ page }) => {
  await page.goto("/");
  await field(page).fill("spiral gala");
  await page.getByRole("button", { name: /^galaxy, in/ }).click();
  await expect(results(page)).toHaveCount(10);
  expect(new URL(page.url()).searchParams.get("q")).toBe("spiral galaxy");
});

test("results are ranked, and every score is the sum of its parts", async ({ page }) => {
  await page.goto("/search?q=artificial+intelligence");
  await expect(results(page)).toHaveCount(10);
  const scores = (await page.locator("[data-score]").allInnerTexts()).map(number);
  expect(scores).toEqual(scores.toSorted((a, b) => b - a));
  for (const index of [0, 1, 2]) {
    const parts = (await results(page).nth(index).locator("[data-part]").allInnerTexts()).map(number);
    expect(parts.reduce((sum, part) => sum + part, 0)).toBeCloseTo(scores[index], 1);
  }
});

test("a typed pattern becomes a wildcard search and is sent unchanged", async ({ page }) => {
  await page.goto("/search?q=black+hole");
  await field(page).fill("comput*");
  const sent = page.waitForRequest("**/api/search/wildcard");
  await page.keyboard.press("Enter");
  expect((await sent).postDataJSON().pattern).toBe("comput*");
  await expect(page.getByText(/matching computer/)).toBeVisible();
});

test("a pattern without letters is explained", async ({ page }) => {
  await page.goto("/search?mode=wildcard&q=**");
  await expect(page.getByRole("alert").first()).toContainText("would match every word");
});

test("sorting and turning pages", async ({ page }) => {
  await page.goto("/search?q=history");
  await page.getByLabel("Sort by").selectOption("title");
  await expect(page).toHaveURL(/sort=title/);
  await page.goto("/search?q=history&page=2");
  await expect(results(page).first()).toContainText("Rank 11");
  await page.getByRole("link", { name: "Next" }).click();
  await expect(results(page).first()).toContainText("Rank 21");
  expect(await page.evaluate(() => scrollY)).toBe(0);
});

test("an article opens, its matches can be stepped through, and back returns to the same place", async ({ page }) => {
  await page.goto("/search?q=black+hole");
  await expect(results(page)).toHaveCount(10);
  await page.evaluate(() => scrollTo(0, 900));
  const link = results(page).nth(3).locator("h2 a");
  const title = await link.innerText();
  await link.click();
  await expect(page.locator("main h1")).toHaveText(title);
  await expect(page.getByRole("link", { name: "Open the original page" })).toHaveAttribute("href", /^https:\/\/en\.wikipedia/);
  await page.keyboard.press("n");
  const first = Number(await page.locator("[data-current]").getAttribute("data-mark"));
  await page.keyboard.press("n");
  await expect(page.locator("[data-current]")).toHaveAttribute("data-mark", String(first + 1));
  await page.goBack();
  await expect(results(page)).toHaveCount(10);
  await expect.poll(() => page.evaluate(() => scrollY)).toBeGreaterThan(850);
});

test("the page in front can be clicked", async ({ page }) => {
  await page.goto("/search?q=black+hole");
  await stageReady(page);
  await expect(async () => {
    await page.mouse.move(1010, 600 + Math.random() * 20);
    expect(await page.locator("[data-stage] canvas").evaluate((canvas) => canvas.style.cursor)).toBe("pointer");
  }).toPass();
  await page.waitForTimeout(2500);
  await page.mouse.click(1010, 600);
  await expect(page.locator("main h1")).toHaveText("Black hole");
});

test("the results can be reached with two keys", async ({ page }) => {
  await page.goto("/search?q=black+hole");
  await expect(results(page)).toHaveCount(10);
  await page.keyboard.press("Tab");
  await expect(page.getByRole("link", { name: "Skip to the content" })).toBeFocused();
  await page.keyboard.press("Enter");
  await page.keyboard.press("Tab");
  await expect(results(page).first().locator("h2 a")).toBeFocused();
});

test("recent searches and the theme are remembered", async ({ page }) => {
  await page.goto("/search?q=moon");
  await expect(results(page)).toHaveCount(10);
  await page.getByRole("button", { name: "Switch to the light theme" }).click();
  await page.goto("/search");
  await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
  await expect(page.getByRole("region", { name: "Recent searches" })).toContainText("moon");
  await page.getByRole("button", { name: "Clear all" }).click();
  await expect(page.getByText("Recent searches")).toHaveCount(0);
});

test("unusual searches give a result page", async ({ page }) => {
  for (const query of ["zzqxv", "<script>alert(1)</script>", "%%%", "كلمة", "a".repeat(200), "the of and"]) {
    await page.goto(`/search?q=${encodeURIComponent(query)}`);
    await expect(page.locator("main h1")).toHaveText(/result|Nothing found/);
  }
});

test("missing documents and addresses are explained", async ({ page }) => {
  for (const path of ["/document/999999", "/document/abc"]) {
    await page.goto(path);
    await expect(page.locator("main h1")).toHaveText("There is no such document");
  }
  await page.goto("/nope");
  await expect(page.locator("main h1")).toHaveText("There is nothing at this address");
});

test("a failed search can be tried again, and a lost server comes back by itself", async ({ page }) => {
  await page.goto("/");
  await page.route("**/api/search", (route) => route.abort());
  await field(page).fill("moon");
  await page.keyboard.press("Enter");
  const again = page.getByRole("button", { name: "Try again" });
  await expect(again).toBeVisible();
  await page.unroute("**/api/search");
  await again.click();
  await expect(results(page)).toHaveCount(10);

  await page.route("**/api/**", (route) => route.abort());
  await page.reload();
  await expect(page.getByText("The search server isn't answering")).toBeVisible();
  await page.unroute("**/api/**");
  await expect(results(page)).toHaveCount(10);
});

test("nothing is wider than the screen", async ({ page }) => {
  const long = `/search?q=${"a".repeat(200)}`;
  for (const [width, height] of [[320, 568], [360, 640], [768, 1024], [1366, 650], [2560, 1300]]) {
    await page.setViewportSize({ width, height });
    for (const path of ["/", "/search", "/about", "/search?q=black+hole+energy+mass+light+star", "/document/7?q=star", long]) {
      await page.goto(path);
      await page.waitForSelector("h1");
      await page.waitForTimeout(300);
      expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth), `${width} ${path}`).toBeLessThanOrEqual(0);
    }
  }
});

test("everything works without WebGL", async ({ page }) => {
  await page.addInitScript(() => {
    const original = HTMLCanvasElement.prototype.getContext;
    HTMLCanvasElement.prototype.getContext = function getContext(kind, ...rest) {
      return String(kind).startsWith("webgl") ? null : original.call(this, kind, ...rest);
    };
  });
  await page.goto("/search?q=star");
  await expect(results(page)).toHaveCount(10);
  problems = problems.filter((text) => !text.includes("WebGL"));
});

test("a score opens its calculation, and the steps add up to it", async ({ page }) => {
  await page.goto("/search?q=black+hole");
  const score = number(await page.locator("[data-score]").first().innerText());
  await page.locator("[data-score]").first().click();
  const dialog = page.getByRole("dialog", { name: "Black hole" });
  await expect(dialog.getByRole("heading", { name: "How long the article is" })).toBeVisible();
  await expect(dialog.getByRole("heading", { name: /The score$/ })).toBeVisible();
  const sum = await dialog.locator("p.title").last().innerText();
  expect(number(sum.split("=").at(-1))).toBeCloseTo(score, 1);
  await page.keyboard.press("Escape");
  await expect(dialog).toHaveCount(0);
});

test("a misspelt word offers the corrected search", async ({ page }) => {
  await page.goto("/search?q=blak+hole");
  await page.getByRole("link", { name: "black hole" }).first().click();
  await expect(page).toHaveURL(/q=black\+hole/);
});

test("the index shows a word's posting list", async ({ page }) => {
  await page.goto("/index?w=Pyramids");
  await expect(page.getByText("Stem, as stored")).toBeVisible();
  await expect(page.getByRole("heading", { name: "The posting list" })).toBeVisible();
  await page.getByRole("link", { name: "Giza pyramid complex" }).click();
  await expect(page.locator("main h1")).toHaveText("Giza pyramid complex");
  await expect(page.getByRole("heading", { name: "Nearby in the archive" })).toBeVisible();
});

test("a pattern with accented letters is searched", async ({ page }) => {
  await page.goto("/");
  await field(page).fill("gödel*");
  const sent = page.waitForRequest("**/api/search/wildcard");
  await page.keyboard.press("Enter");
  expect((await sent).postDataJSON().pattern).toBe("gödel*");
  await expect(results(page).first()).toContainText("Gödel");
});

test("every counted occurrence can be reached, those in section titles too", async ({ page }) => {
  await page.goto("/document/739?q=egypt");
  const article = page.locator("article");
  await expect(article.locator("h2 mark").first()).toBeVisible();
  const counted = number(await page.locator("[data-hits]").first().innerText());
  expect(await article.locator("mark").count()).toBe(counted);
});

test("the score names both word counts of the article", async ({ page }) => {
  await page.goto("/search?q=ancient+egypt");
  const words = number((await results(page).first().getByText(/[\d,]+ words/).first().innerText()).split(" ")[0]);
  await page.locator("[data-score]").first().click();
  const dialog = page.getByRole("dialog");
  await expect(dialog).toContainText(`This article has ${words.toLocaleString("en-US")} words. Without the common words`);
});

test("the page follows the device's theme until one is chosen", async ({ browser }) => {
  const context = await browser.newContext({ colorScheme: "light" });
  const page = await context.newPage();
  await page.goto("/");
  await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
  await page.getByRole("button", { name: "Switch to the dark theme" }).click();
  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await context.close();
});

test("an address with a pattern a search refuses opens the article unmarked", async ({ page }) => {
  await page.goto("/document/573?q=*&mode=wildcard");
  await expect(page.locator("main h1")).toHaveText("Ancient Egypt");
  await expect(page.locator("article p").first()).toBeVisible();
  await expect(page.locator("article mark")).toHaveCount(0);
});
