"""Generate a standalone interactive HTML view of a Mesa run."""

import json
from pathlib import Path
from typing import Any


def _script_json(data: dict[str, Any]) -> str:
  return (
    json.dumps(data, ensure_ascii=False)
    .replace("&", "\\u0026")
    .replace("<", "\\u003c")
    .replace(">", "\\u003e")
    .replace("\u2028", "\\u2028")
    .replace("\u2029", "\\u2029")
  )


def _persona_embedding_key(
  agents: list[dict[str, Any]],
) -> tuple[tuple[float, ...], ...]:
  try:
    embeddings = [
      [float(value) for value in agent["embedding_pca10"]]
      for agent in agents
    ]
  except (KeyError, TypeError, ValueError) as exc:
    raise ValueError(
      "Each agent must include a numeric embedding_pca10 to render the persona map"
    ) from exc

  if any(len(embedding) != 10 for embedding in embeddings):
    raise ValueError("Each persona embedding_pca10 must contain 10 values")

  return tuple(tuple(embedding) for embedding in embeddings)


def _persona_tsne(agents: list[dict[str, Any]]) -> list[list[float]] | None:
  if len(agents) <= 5:
    return None

  from sklearn.manifold import TSNE
  import numpy as np

  coordinates = TSNE(
    n_components=2,
    perplexity=5,
    init="pca",
    learning_rate="auto",
    random_state=0,
  ).fit_transform(np.asarray(_persona_embedding_key(agents), dtype=float))
  return coordinates.tolist()


def render_html(
  data: dict[str, Any],
  persona_tsne: list[list[float]] | None = None,
) -> str:
  if not isinstance(data.get("mode"), str) or data["mode"] not in {
    "subjective", "objective",
  }:
    raise ValueError("output JSON must include mode as 'subjective' or 'objective'")

  if persona_tsne is None:
    persona_tsne = _persona_tsne(data.get("agents", []))
  data["persona_tsne"] = persona_tsne
  embedded_data = _script_json(data)
  return """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Opinion dynamics</title>
  <script>
    window.MathJax = {
      tex: {
        inlineMath: [['\\\\(', '\\\\)'], ['$', '$']],
        displayMath: [['\\\\[', '\\\\]'], ['$$', '$$']]
      },
      options: { skipHtmlTags: ['script', 'noscript', 'style', 'textarea', 'pre', 'code'] }
    };
  </script>
  <script defer src="https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-chtml.js"></script>
  <style>
    :root {
      color-scheme: light;
      font: 16px/1.5 system-ui, sans-serif;
      color: #202124;
      background: #f7f8fa;
    }
    * { box-sizing: border-box; }
    body { max-width: 1200px; margin: 0 auto; padding: 2rem 1.25rem 4rem; }
    h1 { margin: 0 0 2.5rem; font-size: clamp(1.5rem, 3vw, 2.25rem); line-height: 1.1; }
    .page-header { margin-bottom: 2.5rem; }
    .page-header h1 { margin: 0; }
    .model-name { margin: .35rem 0 0; color: #5f6368; font-size: .85rem; }
    h2 { margin: 2rem 0 1rem; }
    h3 { margin-top: 0; }
    .panel { padding: 1.25rem; border: 1px solid #dfe1e5; border-radius: 12px; background: white; }
    button { font: inherit; }
    .legend { display: flex; gap: .6rem 1.2rem; flex-wrap: wrap; margin: .75rem 0 1rem; }
    .legend span { display: inline-flex; align-items: center; gap: .4rem; }
    .swatch { display: inline-block; width: 1rem; height: 1rem; border: 1px solid #777; border-radius: 3px; }
    .connection-swatch { display: inline-block; width: 1rem; height: 1rem; border: 1px solid #777; border-radius: 3px; }
    .connection-swatch.concordant { background: #218739; }
    .connection-swatch.discordant { background: repeating-linear-gradient(135deg, #c62828 0 2px, #ef9a9a 2px 4px); }
    .heatmap-scroll { overflow-x: auto; padding-bottom: .5rem; }
    .heatmap-layout { display: grid; grid-template-columns: max-content max-content; gap: .75rem; width: max-content; }
    .network-heading { height: 12px; display: flex; align-items: center; font-weight: 650; font-size: .6rem; line-height: 1; }
    .connection-matrix { width: max-content; margin: 0; border-collapse: separate; border-spacing: 1px 0; table-layout: fixed; }
    .connection-matrix th, .connection-matrix td { min-width: 12px; padding: 0; border: 0; }
    .connection-matrix thead th { height: 12px; }
    .connection-matrix tbody th, .connection-matrix tbody td { height: 24px; vertical-align: middle; }
    .connection-matrix th:first-child { width: 27px; min-width: 27px; }
    .connection-matrix .connection-axis { text-align: center; font-size: .65rem; font-weight: 500; white-space: nowrap; }
    .connection-axis-button { width: 100%; min-width: 0; border: 0; padding: 0; color: inherit; background: transparent; font: inherit; font-size: .65rem; cursor: crosshair; }
    .connection-axis-button:focus-visible { outline: 2px solid #174ea6; }
    .connection-cell { width: 12px; height: 24px; padding: 0; border: 0; transition: opacity .12s; }
    .connection-mark { display: inline-block; width: 10px; height: 10px; vertical-align: middle; transition: transform .12s; }
    .connection-mark.concordant { background: #218739; }
    .connection-mark.discordant { background: repeating-linear-gradient(135deg, #c62828 0 2px, #ef9a9a 2px 4px); }
    .connection-mark.no-link { background: #f1f3f4; }
    .connection-mark.is-highlighted { position: relative; z-index: 1; transform: scale(1.3); }
    table { border-collapse: collapse; table-layout: fixed; }
    th, td { height: 24px; padding: .1rem; text-align: center; border: 1px solid #e1e3e6; font-size: .7rem; line-height: 1.15; }
    thead th { background: #f1f3f4; font-weight: 650; }
    th.agent-heading, td.agent-label { width: 88px; }
    th.step-heading, td.spin-cell { width: 28px; }
    td.agent-label { padding: .2rem .5rem; text-align: left; background: white; }
    .agent-label button { border: 0; padding: .05rem .2rem; color: #174ea6; background: transparent; text-decoration: underline; cursor: pointer; }
    .spin-cell { font-size: .65rem; font-weight: 400; }
    .neutral { color: #555; background: #eee; }
    .persona-panel { margin-top: 1rem; }
    .persona-panel header { display: flex; align-items: center; justify-content: space-between; gap: 1rem; }
    .persona-panel h3 { margin: 0; }
    .persona-cell { height: auto; text-align: left; font-size: 1rem; }
    .persona-text { white-space: pre-wrap; overflow-wrap: anywhere; }
    .persona-text mjx-container[display="true"] { max-width: 100%; overflow-x: auto; overflow-y: hidden; }
    .persona-map-controls { display: flex; align-items: center; justify-content: center; gap: 1rem; margin-bottom: 1rem; }
    .persona-map-controls button { min-width: 2.5rem; }
    #persona-map-step { min-width: 7rem; text-align: center; }
    #persona-map { display: block; width: 100%; height: auto; min-height: 18rem; }
    #persona-map-stage { position: relative; }
    #persona-message-tooltip { position: absolute; z-index: 1; width: min(34rem, calc(100% - 2rem)); max-height: 70%; overflow: auto; padding: 1rem; border: 1px solid #dfe1e5; border-radius: 8px; background: rgba(255, 255, 255, .97); box-shadow: 0 4px 16px rgba(0, 0, 0, .22); pointer-events: none; }
    #persona-message-tooltip h3 { margin: 0 0 .4rem; }
    #persona-message-tooltip p { margin: 0; white-space: pre-wrap; overflow-wrap: anywhere; }
    .persona-link { stroke: #777; stroke-opacity: .3; stroke-width: 1.5; }
    .persona-node { stroke: #202124; stroke-width: 1.5; cursor: pointer; }
    .persona-node:focus { stroke-width: 3; outline: none; }
    #persona-details { min-height: 5rem; margin-top: .75rem; padding: 1rem; border-radius: 8px; background: #f7f8fa; }
    #persona-details h3 { margin: 0 0 .4rem; }
    #persona-details p { margin: .4rem 0 0; white-space: pre-wrap; overflow-wrap: anywhere; }
    .muted { color: #5f6368; }
    @media (max-width: 600px) {
      body { padding: 1.25rem .75rem 3rem; }
      .panel { padding: .85rem; }
    }
  </style>
</head>
<body>
  <main>
    <header class="page-header">
      <h1 id="question"></h1>
      <p id="model-name" class="model-name" hidden></p>
    </header>
    <header><h3 id="choices"></h3></header>
    <section aria-labelledby="dynamics-heading">
      <h2 id="dynamics-heading">Opinion Dynamics</h2>
      <div class="panel">
        <div id="legend" class="legend" aria-label="Heatmap legend"></div>
        <div class="heatmap-scroll">
          <div class="heatmap-layout">
            <div>
              <div id="network-heading" class="network-heading" title="Hover a cell or agent label to trace its links.">Connections · hover to trace</div>
              <table id="network" class="connection-matrix" aria-label="Agent connection matrix: rows and columns represent agents"></table>
            </div>
            <table aria-label="Agent opinions by step">
              <thead id="heatmap-head"></thead>
              <tbody id="heatmap-body"></tbody>
            </table>
          </div>
        </div>
        <aside id="persona-panel" class="persona-panel panel" hidden>
          <header>
            <h3 id="persona-title"></h3>
            <button id="persona-close" type="button">Close</button>
          </header>
          <p id="persona-text" class="persona-text"></p>
        </aside>
      </div>
    </section>
    <section aria-labelledby="persona-map-heading">
      <h2 id="persona-map-heading">Persona Network in t-SNE Space</h2>
      <div class="panel">
        <p class="muted">Personas are projected from their PCA10 embeddings using t-SNE (perplexity 5). Red circles have dashed outlines; dashed links indicate negative interactions. Hover over a circle to preview its message, or click it to show the persona below.</p>
        <div class="persona-map-controls">
          <button id="persona-map-previous" type="button" aria-label="Previous timestep">&larr;</button>
          <strong id="persona-map-step" aria-live="polite"></strong>
          <button id="persona-map-next" type="button" aria-label="Next timestep">&rarr;</button>
        </div>
        <div id="persona-map-stage">
          <svg id="persona-map" viewBox="0 0 800 520" role="img" aria-label="Persona interaction network projected into two-dimensional t-SNE space"></svg>
          <aside id="persona-message-tooltip" hidden aria-live="polite"></aside>
        </div>
        <aside id="persona-details" aria-live="polite">Click a persona circle to show its description here.</aside>
      </div>
    </section>
  </main>
  <script>
    const data = __RUN_DATA__;
    const agents = Array.isArray(data.agents) ? data.agents : [];
    const matrix = Array.isArray(data.J) ? data.J : [];
    const personaCoordinates = Array.isArray(data.persona_tsne)
      ? data.persona_tsne
      : [];
    const mode = data.mode;
    const correctAnswer = typeof data.answer === "string"
      ? data.answer.trim().toUpperCase()
      : "";
    const hasCorrectAnswer = correctAnswer === "A" || correctAnswer === "B";
    const spinSteps = agents.reduce(
      (max, agent) => Math.max(
        max,
        Array.isArray(agent.spins) ? agent.spins.length : 0
      ),
      0
    );
    const messageSteps = agents.reduce(
      (max, agent) => Math.max(
        max,
        Array.isArray(agent.messages) ? agent.messages.length : 0
      ),
      0
    );
    const hasInitialSpin = spinSteps === messageSteps + 1;
    const head = document.getElementById("heatmap-head");
    const body = document.getElementById("heatmap-body");
    const network = document.getElementById("network");
    let highlightConnections = () => {};
    let resetConnections = () => {};

    document.getElementById("question").textContent = data.question || "Opinion dynamics";
    const modelName = document.getElementById("model-name");
    if (typeof data.model === "string" && data.model) {
      modelName.textContent = `Model: ${data.model}`;
      modelName.hidden = false;
    }
    const choices = Object.entries(data.choices || {});
    const choicesHeading = document.getElementById("choices");
    choicesHeading.hidden = choices.length === 0;
    if (choices.length) {
      choicesHeading.textContent =
        "Choices: " + choices.map(([key, value]) => {
          const choiceText = String(value);
          const latexDelimiter = String.fromCharCode(92);
          const containsLatex = new RegExp(`${latexDelimiter}[a-zA-Z]+|[_^]`).test(choiceText);
          const alreadyDelimited = choiceText.includes(`${latexDelimiter}(`)
            || choiceText.includes(`${latexDelimiter}[`)
            || choiceText.includes("$");
          const renderedChoice = containsLatex && !alreadyDelimited
            ? `${latexDelimiter}(${choiceText}${latexDelimiter})`
            : choiceText;
          return `${key}: ${renderedChoice}`;
        }).join(" | ");
    }

    
    function addLegend() {
      const entries = mode === "objective"
        ? hasCorrectAnswer
          ? [["#ccebd3", `Correct (${correctAnswer})`], ["#f5cccc", "Incorrect"]]
          : [["#cfe5ff", "Option A"], ["#fff0a6", "Option B"]]
        : [["#ccebd3", "Agree"], ["#f5cccc", "Disagree"]];
      const legend = document.getElementById("legend");
      legend.replaceChildren();
      for (const [color, label] of entries) {
        const item = document.createElement("span");
        const swatch = document.createElement("i");
        swatch.className = "swatch";
        swatch.style.backgroundColor = color;
        item.append(swatch, document.createTextNode(label));
        legend.append(item);
      }
      const noOpinion = document.createElement("span");
      const neutralSwatch = document.createElement("i");
      neutralSwatch.className = "swatch";
      neutralSwatch.style.backgroundColor = "#eee";
      noOpinion.append(neutralSwatch, document.createTextNode("No Opinion"));
      legend.append(noOpinion);

      for (const [color, label] of [
        ["concordant", "Positive link"],
        ["discordant", "Negative link"]
      ]) {
        const item = document.createElement("span");
        const swatch = document.createElement("i");
        swatch.className = `connection-swatch ${color}`;
        item.append(swatch, document.createTextNode(label));
        legend.append(item);
      }
    }

    function renderNetwork() {
      network.replaceChildren();
      const heading = document.getElementById("network-heading");

      function resetHighlight() {
        heading.textContent = "Connections · hover to trace";
        heading.title = "Hover a cell or agent label to trace its links.";
        for (const cell of network.querySelectorAll(".connection-cell")) {
          cell.style.opacity = "1";
          cell.firstElementChild?.classList.remove("is-highlighted");
        }
      }

      function highlightAgent(position) {
        const agent = agents[position];
        const linked = [];
        for (let other = 0; other < agents.length; other++) {
          const outgoing = Number(matrix[position]?.[other] || 0);
          const incoming = Number(matrix[other]?.[position] || 0);
          if (other !== position && (outgoing !== 0 || incoming !== 0)) {
            linked.push(agents[other].index);
          }
        }
        heading.textContent = linked.length
          ? `agent ${agent.index}: ${linked.length} links highlighted`
          : `agent ${agent.index} has no links`;
        heading.title = linked.length
          ? `agent ${agent.index} connected to ${linked.map((index) => `agent ${index}`).join(", ")}`
          : heading.textContent;
        for (const cell of network.querySelectorAll(".connection-cell")) {
          const incident =
            cell.dataset.sourcePosition === String(position) ||
            cell.dataset.targetPosition === String(position);
          cell.style.opacity = incident ? "1" : "0.15";
          cell.firstElementChild.classList.toggle(
            "is-highlighted",
            incident && Number(cell.dataset.value) !== 0
          );
        }
      }

      function highlightConnection(source, target, value) {
        heading.textContent = `agent ${source} ↔ agent ${target}: J = ${value}`;
        heading.title = heading.textContent;
        for (const cell of network.querySelectorAll(".connection-cell")) {
          const active =
            cell.dataset.source === String(source) &&
            cell.dataset.target === String(target);
          cell.style.opacity = active ? "1" : "0.15";
          cell.firstElementChild.classList.toggle("is-highlighted", active && value !== 0);
        }
      }
      highlightConnections = highlightAgent;
      resetConnections = resetHighlight;

      const thead = document.createElement("thead");
      const headingRow = document.createElement("tr");
      const corner = document.createElement("th");
      corner.className = "connection-axis";
      corner.scope = "col";
      corner.textContent = "agent";
      corner.title = "Rows and columns represent agents";
      headingRow.append(corner);
      for (let target = 0; target < agents.length; target++) {
        const th = document.createElement("th");
        th.className = "connection-axis";
        th.scope = "col";
        const button = document.createElement("button");
        button.type = "button";
        button.className = "connection-axis-button";
        button.textContent = agents[target].index;
        button.title = `Highlight links to and from agent ${agents[target].index}`;
        button.addEventListener("pointerenter", () => highlightAgent(target));
        button.addEventListener("pointerleave", resetHighlight);
        button.addEventListener("focus", () => highlightAgent(target));
        button.addEventListener("blur", resetHighlight);
        th.append(button);
        headingRow.append(th);
      }
      thead.append(headingRow);
      network.append(thead);

      const tbody = document.createElement("tbody");
      for (let source = 0; source < agents.length; source++) {
        const row = document.createElement("tr");
        const th = document.createElement("th");
        th.className = "connection-axis";
        th.scope = "row";
        const button = document.createElement("button");
        button.type = "button";
        button.className = "connection-axis-button";
        button.textContent = agents[source].index;
        button.title = `Highlight links to and from agent ${agents[source].index}`;
        button.addEventListener("pointerenter", () => highlightAgent(source));
        button.addEventListener("pointerleave", resetHighlight);
        button.addEventListener("focus", () => highlightAgent(source));
        button.addEventListener("blur", resetHighlight);
        th.append(button);
        row.append(th);

        for (let target = 0; target < agents.length; target++) {
          const cell = document.createElement("td");
          cell.className = "connection-cell";
          const value = Number(matrix[source]?.[target] || 0);
          const mark = document.createElement("span");
          mark.className = `connection-mark ${value > 0 ? "concordant" : value < 0 ? "discordant" : "no-link"}`;
          cell.dataset.source = agents[source].index;
          cell.dataset.target = agents[target].index;
          cell.dataset.sourcePosition = source;
          cell.dataset.targetPosition = target;
          cell.dataset.value = value;
          cell.title = `agent ${agents[source].index} ↔ agent ${agents[target].index}: J = ${value}`;
          cell.setAttribute("aria-label", cell.title);
          cell.append(mark);
          cell.addEventListener("pointerenter", () => {
            highlightConnection(agents[source].index, agents[target].index, value);
          });
          cell.addEventListener("pointerleave", resetHighlight);
          row.append(cell);
        }
        tbody.append(row);
      }
      network.append(tbody);
      resetHighlight();
    }

    function renderHeatmap() {
      addLegend();
      head.replaceChildren();
      body.replaceChildren();

      const headerRow = document.createElement("tr");
      const agentHeading = document.createElement("th");
      agentHeading.className = "agent-heading";
      agentHeading.scope = "col";
      agentHeading.textContent = "Agent";
      headerRow.append(agentHeading);
      for (let step = 0; step < spinSteps; step++) {
        const th = document.createElement("th");
        th.className = "step-heading";
        th.scope = "col";
        const stepNumber = hasInitialSpin ? step : step + 1;
        th.textContent = hasInitialSpin && step === 0 ? "I" : String(stepNumber);
        th.title = hasInitialSpin && step === 0 ? "Initial" : `Step ${stepNumber}`;
        headerRow.append(th);
      }
      head.append(headerRow);

      for (const agent of agents) {
        const row = document.createElement("tr");
        const label = document.createElement("td");
        label.className = "agent-label";
        const button = document.createElement("button");
        button.type = "button";
        button.textContent = `agent ${agent.index}`;
        button.addEventListener("click", () => showPersona(agent, row));
        button.addEventListener("pointerenter", () => {
          highlightConnections(agents.indexOf(agent));
        });
        button.addEventListener("pointerleave", resetConnections);
        button.addEventListener("focus", () => {
          highlightConnections(agents.indexOf(agent));
        });
        button.addEventListener("blur", resetConnections);
        label.append(button);
        row.append(label);

        for (let step = 0; step < spinSteps; step++) {
          const spin = agent.spins?.[step];
          const cell = document.createElement("td");
          cell.className = "spin-cell";
          if (spin === 1 || spin === -1) {
            if (mode === "objective") {
              const answer = spin === 1 ? "A" : "B";
              cell.textContent = answer;
              cell.style.backgroundColor = hasCorrectAnswer
                ? answer === correctAnswer ? "#ccebd3" : "#f5cccc"
                : spin === 1 ? "#cfe5ff" : "#fff0a6";
            } else {
              cell.textContent = spin === 1 ? "A" : "D";
              cell.style.backgroundColor = spin === 1 ? "#ccebd3" : "#f5cccc";
            }
          } else {
            cell.classList.add("neutral");
            cell.textContent = spin === 0 ? "Undecided" : "—";
          }
          const timeLabel = hasInitialSpin && step === 0
            ? "initial"
            : `step ${hasInitialSpin ? step : step + 1}`;
          cell.title = `agent ${agent.index}, ${timeLabel}: ${cell.textContent}`;
          row.append(cell);
        }
        body.append(row);
      }
    }

    const personaPanel = document.getElementById("persona-panel");
    let personaRow = null;
    function clearMath(element) {
      if (window.MathJax?.typesetClear) {
        window.MathJax.typesetClear([element]);
      }
    }
    function typesetMath(element) {
      if (window.MathJax?.typesetPromise) {
        return window.MathJax.typesetPromise([element]);
      }
      return Promise.resolve();
    }
    function showPersona(agent, agentRow) {
      personaRow?.remove();
      personaRow = document.createElement("tr");
      const personaCell = document.createElement("td");
      personaCell.className = "persona-cell";
      personaCell.colSpan = spinSteps + 1;
      personaCell.append(personaPanel);
      personaRow.append(personaCell);
      agentRow.after(personaRow);
      document.getElementById("persona-title").textContent = `agent ${agent.index}`;
      const personaText = document.getElementById("persona-text");
      clearMath(personaText);
      personaText.textContent = agent.persona || "";
      personaPanel.hidden = false;
      typesetMath(personaText);
    }
    window.addEventListener("load", () => {
      const personaText = document.getElementById("persona-text");
      if (!personaPanel.hidden) typesetMath(personaText);
      typesetMath(choicesHeading);
    });
    document.getElementById("persona-close").addEventListener("click", () => {
      personaPanel.hidden = true;
      personaRow?.remove();
      personaRow = null;
    });

    const personaMap = document.getElementById("persona-map");
    const personaMapStep = document.getElementById("persona-map-step");
    const personaMapPrevious = document.getElementById("persona-map-previous");
    const personaMapNext = document.getElementById("persona-map-next");
    const personaDetails = document.getElementById("persona-details");
    const personaMapStage = document.getElementById("persona-map-stage");
    const personaMessageTooltip = document.getElementById("persona-message-tooltip");
    const svgNamespace = "http://www.w3.org/2000/svg";
    let personaMapTimestep = 0;
    let activePersonaNode = null;
    const personaColors = spin => {
      if (spin !== 1 && spin !== -1) return "#757575";
      if (mode === "objective") {
        const answer = spin === 1 ? "A" : "B";
        if (hasCorrectAnswer) {
          return answer === correctAnswer ? "#218739" : "#c62828";
        }
        return spin === 1 ? "#1565c0" : "#f9a825";
      }
      return spin === 1 ? "#218739" : "#c62828";
    };

    function showPersonaDetails(agent) {
      clearMath(personaDetails);
      personaDetails.replaceChildren();
      const title = document.createElement("h3");
      title.textContent = `Agent ${agent.index}`;
      const persona = document.createElement("p");
      persona.textContent = agent.persona || "No persona description available.";
      personaDetails.append(title, persona);
      typesetMath(personaDetails);
    }

    function positionPersonaMessage(node) {
      if (personaMessageTooltip.hidden) return;

      const stageRect = personaMapStage.getBoundingClientRect();
      const nodeRect = node.getBoundingClientRect();
      const tooltipRect = personaMessageTooltip.getBoundingClientRect();
      const margin = 10;
      const nodeCenterX = nodeRect.left + nodeRect.width / 2 - stageRect.left;
      const nodeTop = nodeRect.top - stageRect.top;
      let left = nodeCenterX - tooltipRect.width / 2;
      left = Math.max(
        margin,
        Math.min(left, stageRect.width - tooltipRect.width - margin),
      );

      let top = nodeTop - tooltipRect.height - margin;
      if (top < margin) {
        top = nodeRect.bottom - stageRect.top + margin;
      }
      top = Math.max(
        margin,
        Math.min(top, stageRect.height - tooltipRect.height - margin),
      );

      personaMessageTooltip.style.left = `${left}px`;
      personaMessageTooltip.style.top = `${top}px`;
    }

    function showPersonaMessage(agent, timestep, node) {
      activePersonaNode = node;
      clearMath(personaMessageTooltip);
      personaMessageTooltip.replaceChildren();
      const title = document.createElement("h3");
      title.textContent = `Agent ${agent.index} · timestep ${timestep}`;
      const message = document.createElement("p");
      message.textContent = timestep >= messageSteps
        ? "No messages were generated at the final timestep; this step only samples opinions."
        : agent.messages?.[timestep] || "No message was recorded for this agent at this timestep.";
      personaMessageTooltip.append(title, message);
      personaMessageTooltip.hidden = false;
      positionPersonaMessage(node);
      typesetMath(personaMessageTooltip).then(() => {
        if (activePersonaNode === node) {
          positionPersonaMessage(node);
        }
      });
    }

    function hidePersonaMessage() {
      activePersonaNode = null;
      clearMath(personaMessageTooltip);
      personaMessageTooltip.hidden = true;
      personaMessageTooltip.replaceChildren();
    }

    function renderPersonaMap() {
      hidePersonaMessage();
      personaMap.replaceChildren();
      const hasProjection = personaCoordinates.length === agents.length
        && agents.length > 5;
      personaMap.hidden = !hasProjection;
      personaMapPrevious.disabled = !hasProjection || personaMapTimestep === 0;
      personaMapNext.disabled = !hasProjection || personaMapTimestep >= spinSteps - 1;
      if (!hasProjection) {
        personaMapStep.textContent = agents.length <= 5
          ? "t-SNE requires at least 6 agents (perplexity 5)."
          : "PCA10 embeddings are unavailable.";
        return;
      }

      const xs = personaCoordinates.map(point => Number(point[0]));
      const ys = personaCoordinates.map(point => Number(point[1]));
      const minX = Math.min(...xs);
      const maxX = Math.max(...xs);
      const minY = Math.min(...ys);
      const maxY = Math.max(...ys);
      const scaleX = value => 55 + (value - minX) / (maxX - minX || 1) * 690;
      const scaleY = value => 55 + (value - minY) / (maxY - minY || 1) * 410;

      personaMapStep.textContent = `Timestep ${personaMapTimestep + 1}/${spinSteps} (t=${personaMapTimestep})`;
      for (let source = 0; source < agents.length; source++) {
        for (let target = source + 1; target < agents.length; target++) {
          const forward = Number(matrix[source]?.[target] || 0);
          const reverse = Number(matrix[target]?.[source] || 0);
          const value = forward || reverse;
          if (!value) continue;
          const link = document.createElementNS(svgNamespace, "line");
          link.setAttribute("x1", scaleX(xs[source]));
          link.setAttribute("y1", scaleY(ys[source]));
          link.setAttribute("x2", scaleX(xs[target]));
          link.setAttribute("y2", scaleY(ys[target]));
          link.setAttribute("class", "persona-link");
          if (forward < 0 || reverse < 0) {
            link.setAttribute("stroke-dasharray", "5 4");
          }
          personaMap.append(link);
        }
      }

      agents.forEach((agent, index) => {
        const node = document.createElementNS(svgNamespace, "circle");
        const spin = agent.spins?.[personaMapTimestep];
        const fillColor = personaColors(spin);
        node.setAttribute("cx", scaleX(xs[index]));
        node.setAttribute("cy", scaleY(ys[index]));
        node.setAttribute("r", "10");
        node.setAttribute("fill", fillColor);
        if (fillColor === "#c62828") {
          node.setAttribute("stroke-dasharray", "3 2");
        }
        node.setAttribute("class", "persona-node");
        node.setAttribute("tabindex", "0");
        node.setAttribute("role", "button");
        node.setAttribute("aria-label", `Agent ${agent.index}, opinion ${spin ?? "unknown"}`);
        node.addEventListener("pointerenter", () => showPersonaMessage(agent, personaMapTimestep, node));
        node.addEventListener("pointerleave", hidePersonaMessage);
        node.addEventListener("focus", () => showPersonaMessage(agent, personaMapTimestep, node));
        node.addEventListener("blur", hidePersonaMessage);
        node.addEventListener("click", () => showPersonaDetails(agent));
        personaMap.append(node);
      });
    }

    function changePersonaMapTimestep(offset) {
      personaMapTimestep = Math.max(0, Math.min(spinSteps - 1, personaMapTimestep + offset));
      renderPersonaMap();
    }

    personaMapPrevious.addEventListener("click", () => changePersonaMapTimestep(-1));
    personaMapNext.addEventListener("click", () => changePersonaMapTimestep(1));
    personaMap.addEventListener("keydown", event => {
      if (event.key === "ArrowLeft" || event.key === "ArrowRight") {
        event.preventDefault();
        changePersonaMapTimestep(event.key === "ArrowLeft" ? -1 : 1);
      }
    });

    renderNetwork();
    renderHeatmap();
    renderPersonaMap();
  </script>
</body>
</html>
""".replace("__RUN_DATA__", embedded_data)


def write_html_report(
  data: dict[str, Any],
  output_path: Path,
  persona_tsne: list[list[float]] | None = None,
) -> None:
  output_path.write_text(render_html(data, persona_tsne), encoding="utf-8")


def main() -> None:
  output_dir = Path(__file__).parent / "outputs"
  found_json = False
  for mode in ("objective", "subjective"):
    input_dir = output_dir / mode / "json"
    html_dir = output_dir / mode / "html"
    json_files = sorted(input_dir.glob("*.json"))
    if not json_files:
      continue

    found_json = True
    html_dir.mkdir(parents=True, exist_ok=True)
    projection_ready = False
    expected_embeddings = None
    persona_tsne = None
    for input_path in json_files:
      print(f"Generating HTML report for {mode} run {input_path.name}...")
      with input_path.open(encoding="utf-8") as file:
        data = json.load(file)
      if data.get("mode") != mode:
        raise ValueError(
          f"Expected mode '{mode}' in {input_path}, found {data.get('mode')!r}"
        )
      agents = data.get("agents", [])
      embeddings = (
        _persona_embedding_key(agents)
        if len(agents) > 5
        else None
      )
      if not projection_ready:
        persona_tsne = _persona_tsne(agents)
        expected_embeddings = embeddings
        projection_ready = True
      elif embeddings != expected_embeddings:
        raise ValueError(
          f"Persona embeddings differ between {mode} run files; "
          "a shared t-SNE projection cannot be used"
        )
      output_path = html_dir / f"{input_path.stem}.html"
      write_html_report(data, output_path, persona_tsne)
      print(f"Report written to {output_path}")

  if not found_json:
    raise FileNotFoundError(f"No run JSON files found under {output_dir}")


if __name__ == "__main__":
  main()
