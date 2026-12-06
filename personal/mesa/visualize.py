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


def render_html(data: dict[str, Any]) -> str:
  if not isinstance(data.get("mode"), str) or data["mode"] not in {
    "subjective", "objective",
  }:
    raise ValueError("output JSON must include mode as 'subjective' or 'objective'")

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
    .timeline-controls { position: sticky; top: .5rem; z-index: 2; display: flex; align-items: center; gap: 1rem; padding: .5rem 0; background: white; }
    #step-slider { flex: 1; min-width: 120px; }
    #message-list { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 18rem), 1fr)); align-items: start; gap: .75rem; margin-top: 1rem; }
    .message-card { padding: .9rem 1rem; border-left: 4px solid #8ab4f8; border-radius: 4px; background: #f8fafd; }
    .message-card h3 { margin: 0 0 .4rem; font-size: 1rem; }
    .message-card p { margin: 0; white-space: pre-wrap; overflow-wrap: anywhere; }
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
    <section aria-labelledby="timeline-heading">
      <h2 id="timeline-heading">Message Timeline</h2>
      <div class="panel">
        <div class="timeline-controls">
          <button id="previous-step" type="button" aria-label="Previous step">&larr;</button>
          <label id="timeline-label" for="step-slider">Step 1</label>
          <input id="step-slider" type="range" min="1" max="1" value="1">
          <button id="next-step" type="button" aria-label="Next step">&rarr;</button>
        </div>
        <div id="message-list" aria-live="polite"></div>
      </div>
    </section>
  </main>
  <script>
    const data = __RUN_DATA__;
    const agents = Array.isArray(data.agents) ? data.agents : [];
    const matrix = Array.isArray(data.J) ? data.J : [];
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
        window.MathJax.typesetPromise([element]);
      }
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
      typesetMath(messageList);
    });
    document.getElementById("persona-close").addEventListener("click", () => {
      personaPanel.hidden = true;
      personaRow?.remove();
      personaRow = null;
    });

    const slider = document.getElementById("step-slider");
    const timelineLabel = document.getElementById("timeline-label");
    const messageList = document.getElementById("message-list");
    slider.max = String(Math.max(messageSteps, 1));
    slider.disabled = messageSteps === 0;

    function renderMessages() {
      const step = Number(slider.value) - 1;
      timelineLabel.textContent = messageSteps ? `Step ${step + 1}` : "No messages";
      clearMath(messageList);
      messageList.replaceChildren();
      if (!messageSteps) {
        messageList.textContent = "No message history is available.";
        return;
      }
      for (const agent of agents) {
        const message = agent.messages?.[step];
        if (message === undefined) continue;
        const card = document.createElement("article");
        card.className = "message-card";
        const title = document.createElement("h3");
        title.textContent = `agent ${agent.index}`;
        const text = document.createElement("p");
        text.textContent = message;
        card.append(title, text);
        messageList.append(card);
      }
      if (!messageList.childElementCount) {
        messageList.textContent = "No messages were recorded for this step.";
      }
      typesetMath(messageList);
    }

    slider.addEventListener("input", renderMessages);
    document.getElementById("previous-step").addEventListener("click", () => {
      slider.value = String(Math.max(1, Number(slider.value) - 1));
      renderMessages();
    });
    document.getElementById("next-step").addEventListener("click", () => {
      slider.value = String(Math.min(messageSteps, Number(slider.value) + 1));
      renderMessages();
    });
    renderNetwork();
    renderHeatmap();
    renderMessages();
  </script>
</body>
</html>
""".replace("__RUN_DATA__", embedded_data)


def write_html_report(data: dict[str, Any], output_path: Path) -> None:
  output_path.write_text(render_html(data), encoding="utf-8")


def main() -> None:
  output_dir = Path(__file__).parent / "outputs"
  input_dir = output_dir / "json"
  html_dir = output_dir / "html"
  json_files = sorted(input_dir.glob("*.json"))
  if not json_files:
    raise FileNotFoundError(f"No JSON files found in {input_dir}")

  html_dir.mkdir(parents=True, exist_ok=True)
  for input_path in json_files:
    print(f"Generating HTML report for {input_path.name}...")
    with input_path.open(encoding="utf-8") as file:
      data = json.load(file)
    write_html_report(data, html_dir / f"{input_path.stem}.html")
    print(f"Report written to {html_dir / f'{input_path.stem}.html'}")


if __name__ == "__main__":
  main()
