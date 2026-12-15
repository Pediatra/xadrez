// Exercícios guiados (FEN): seleção, objetivo e estado do exercício.
// O posicionamento e a verificação do resultado ficam no app.js, que controla
// o tabuleiro; aqui só cuidamos da interface do seletor.

const CATEGORY_LABELS = {
  mate: "Xeque-mates básicos",
  tactic: "Táticas",
};

let elements = null;
let catalog = [];

function fillObjective(drill) {
  const box = elements.objective;
  box.replaceChildren();
  box.hidden = !drill;
  if (!drill) return;

  const text = document.createElement("p");
  text.className = "drill-objective-text";
  text.textContent = drill.objective;
  box.append(text);

  const tips = Array.isArray(drill.tips) ? drill.tips : [];
  if (tips.length) {
    const details = document.createElement("details");
    details.className = "drill-tips";
    const summary = document.createElement("summary");
    summary.textContent = "Como pensar";
    const list = document.createElement("ul");
    for (const tip of tips) {
      const item = document.createElement("li");
      item.textContent = tip;
      list.append(item);
    }
    details.append(summary, list);
    box.append(details);
  }
}

function buildOptions(drills) {
  const select = elements.select;
  select.replaceChildren();

  const free = document.createElement("option");
  free.value = "";
  free.textContent = "Partida livre";
  select.append(free);

  for (const category of ["mate", "tactic"]) {
    const group = document.createElement("optgroup");
    group.label = CATEGORY_LABELS[category] ?? category;
    let count = 0;
    for (const drill of drills) {
      if (drill.category !== category) continue;
      const option = document.createElement("option");
      option.value = drill.id;
      option.textContent = drill.name;
      group.append(option);
      count += 1;
    }
    if (count) select.append(group);
  }
}

export async function initDrills({ onSelect, onRestart, onExit }) {
  const select = document.querySelector("#drill-select");
  const restart = document.querySelector("#drill-restart");
  const exit = document.querySelector("#drill-exit");
  const objective = document.querySelector("#drill-objective");
  const status = document.querySelector("#drill-status");

  elements = { select, restart, exit, objective, status };

  select.addEventListener("change", () => {
    const drill = catalog.find((item) => item.id === select.value) ?? null;
    if (drill) onSelect?.(drill);
    else onExit?.();
  });
  restart.addEventListener("click", () => onRestart?.());
  exit.addEventListener("click", () => onExit?.());

  try {
    const response = await fetch("/drills");
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const payload = await response.json();
    catalog = Array.isArray(payload.drills) ? payload.drills : [];
  } catch (error) {
    console.warn("Não foi possível carregar os exercícios:", error);
    select.disabled = true;
    return null;
  }

  buildOptions(catalog);
  return {
    setActive(drill) {
      select.value = drill?.id ?? "";
      restart.disabled = !drill;
      exit.hidden = !drill;
      fillObjective(drill);
    },
    setStatus(text, kind = "info") {
      status.hidden = !text;
      status.textContent = text ?? "";
      status.dataset.state = text ? kind : "";
    },
  };
}
