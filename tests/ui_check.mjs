// Load the dashboard in headless Chrome, switch months, and screenshot it.
import { chromium } from "/workspace/nextwork-portfolio/tools-node/node_modules/playwright-core/index.mjs";
const url = process.argv[2] || "http://127.0.0.1:5180/";
const b = await chromium.launch({ executablePath: "/usr/bin/google-chrome", args: ["--no-sandbox"] });
const p = await b.newPage({ viewport: { width: 900, height: 900 } }); const errs = []; p.on("pageerror", e => errs.push(e.message));
await p.goto(url); await p.waitForSelector("table");
const months = await p.$$eval("#m option", o => o.map(x => x.value));
const nov = await p.$$eval("tr", r => r.map(x => x.innerText.replace(/\s+/g, " ")));
await p.screenshot({ path: "docs/dashboard.png", fullPage: true });
await p.selectOption("#m", "2026-09"); await p.waitForTimeout(500);
const sep = await p.locator("#s p").innerText();
console.log(`months=${months.join(",")} errors=${errs.length}\nNov rows: ${nov.join(" | ")}\nSep: ${sep}`);
console.log(errs.length === 0 && months.length === 3 && nov.some(r => r.includes("over by")) ? "UI OK" : "UI FAIL"); await b.close();
