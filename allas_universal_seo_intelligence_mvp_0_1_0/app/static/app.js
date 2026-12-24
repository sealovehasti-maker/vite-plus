const form = document.querySelector("#analysisForm");
const urlInput = document.querySelector("#urlInput");
const analyzeButton = document.querySelector("#analyzeButton");
const status = document.querySelector("#status");
const results = document.querySelector("#results");
const installButton = document.querySelector("#installButton");
let installPrompt = null;

function addPairs(target, pairs) {
  target.replaceChildren();
  for (const [label, value] of pairs) {
    const pair = document.createElement("div");
    pair.className = "pair";
    const term = document.createElement("dt");
    const description = document.createElement("dd");
    term.textContent = label;
    description.textContent = value == null || value === "" ? "Not found" : String(value);
    pair.append(term, description);
    target.append(pair);
  }
}

function renderResult(data) {
  document.querySelector("#score").textContent = String(data.score);
  document.querySelector("#scoreNote").textContent = data.score_note;

  addPairs(document.querySelector("#metadata"), [
    ["URL", data.url],
    ["Title", data.title],
    ["Description", data.meta_description],
    ["Canonical", data.canonical],
    ["HTML language", data.html_language],
    ["Robots", data.robots],
  ]);

  addPairs(document.querySelector("#structure"), [
    ["H1", data.headings.h1],
    ["H2", data.headings.h2],
    ["H3", data.headings.h3],
    ["Images", data.images.total],
    ["Alt coverage", `${data.images.alt_coverage_percent}%`],
    ["JSON-LD", `${data.json_ld.valid_blocks}/${data.json_ld.blocks} valid`],
  ]);

  const container = document.querySelector("#recommendations");
  container.replaceChildren();
  if (!data.recommendations.length) {
    const empty = document.createElement("p");
    empty.textContent = "No checked recommendation remains.";
    container.append(empty);
  } else {
    for (const item of data.recommendations) {
      const card = document.createElement("article");
      card.className = "recommendation";
      const title = document.createElement("strong");
      title.textContent = item.recommendation;
      const evidence = document.createElement("p");
      evidence.textContent = item.evidence;
      const source = document.createElement("small");
      source.textContent = item.affected_url;
      card.append(title, evidence, source);
      container.append(card);
    }
  }

  results.hidden = false;
  results.scrollIntoView({ behavior: "smooth", block: "start" });
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  analyzeButton.disabled = true;
  status.textContent = "Analyzing public page…";

  try {
    const response = await fetch("/api/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url: urlInput.value.trim() }),
    });
    const data = await response.json();
    if (!response.ok) {
      throw new Error(typeof data.detail === "string" ? data.detail : "Analysis failed.");
    }
    renderResult(data);
    status.textContent = "Analysis complete. Evidence state: prototype/unverified.";
  } catch (error) {
    status.textContent = error instanceof Error ? error.message : "Analysis failed.";
  } finally {
    analyzeButton.disabled = false;
  }
});

window.addEventListener("beforeinstallprompt", (event) => {
  event.preventDefault();
  installPrompt = event;
  installButton.hidden = false;
});

installButton.addEventListener("click", async () => {
  if (!installPrompt) return;
  installPrompt.prompt();
  await installPrompt.userChoice;
  installPrompt = null;
  installButton.hidden = true;
});

if ("serviceWorker" in navigator) {
  window.addEventListener("load", () => navigator.serviceWorker.register("/sw.js"));
}
