import assert from "node:assert/strict";
import { buildSync } from "esbuild";

const bundled = buildSync({
  entryPoints: ["src/demo/demoRoutes.ts"],
  bundle: true,
  write: false,
  format: "esm",
  platform: "node",
});

const mod = await import(`data:text/javascript;base64,${Buffer.from(bundled.outputFiles[0].text).toString("base64")}`);
const { resolveDemoRoute } = mod;

const loginRes = resolveDemoRoute("POST", "/auth/login", {});
assert.equal(loginRes.status, 200);
assert.equal(loginRes.body.data.user.role, "PREMIUM");

const reportRes = resolveDemoRoute("GET", "/reports/demo-report-001", null);
assert.equal(reportRes.status, 200);
assert.equal(reportRes.body.data.score_composite, 31);
assert.equal(reportRes.body.data.heatmap_annotations.length, 4);

const paraphraseRes = resolveDemoRoute("POST", "/chat/paraphrase", { text: "Contoh kalimat." });
assert.equal(paraphraseRes.status, 200);
assert.equal(paraphraseRes.body.data.variations.length, 3);

console.log("demoRoutes.test.mjs passed!");
