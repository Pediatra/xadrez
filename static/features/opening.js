// Monitor dos princípios de abertura (lances 1 a 10). Calculado no navegador
// a partir do histórico do chess.js; também gera um resumo curto para o chat.

const OPENING_PLIES = 20; // 10 lances de cada lado
const CENTER_PAWN_SQUARES = ["d4", "e4"];
const HOME_KNIGHTS = ["b1", "g1"];
const HOME_BISHOPS = ["c1", "f1"];

function whiteMoves(history) {
  return history.filter((move) => move.color === "w");
}

function countRepeatedPieces(moves) {
  // Segue a identidade de cada peça pela casa de origem entre lances brancos.
  const pieceAt = new Map();
  let nextId = 1;
  let repeats = 0;
  for (const move of moves) {
    if (move.piece === "p" || move.piece === "k") {
      pieceAt.delete(move.from);
      continue;
    }
    const id = pieceAt.get(move.from);
    pieceAt.delete(move.from);
    if (id === undefined) {
      pieceAt.set(move.to, nextId++);
    } else {
      repeats += 1;
      pieceAt.set(move.to, id);
    }
  }
  return repeats;
}

export function evaluateOpening(game) {
  const history = game.history({ verbose: true });
  if (history.length === 0) return null;

  const moves = whiteMoves(history);
  if (moves.length === 0) return null;

  const inWindow = history.length <= OPENING_PLIES;
  const moveNumber = moves.length;

  let centerPawns = 0;
  for (const square of CENTER_PAWN_SQUARES) {
    const piece = game.get(square);
    if (piece && piece.color === "w" && piece.type === "p") centerPawns += 1;
  }

  const knights = HOME_KNIGHTS.filter((from) =>
    moves.some((move) => move.piece === "n" && move.from === from),
  ).length;
  const bishops = HOME_BISHOPS.filter((from) =>
    moves.some((move) => move.piece === "b" && move.from === from),
  ).length;

  const castled = moves.some(
    (move) =>
      move.san.startsWith("O-O") ||
      (move.piece === "k" && ["g1", "c1"].includes(move.to)),
  );

  const queenIndex = moves.findIndex((move) => move.piece === "q");
  const queenEarly = queenIndex >= 0 && queenIndex < 3;
  const repeats = countRepeatedPieces(moves);

  const items = [
    {
      key: "center",
      label: "Centro",
      state: centerPawns >= 1 ? "ok" : "pending",
      detail:
        centerPawns >= 2
          ? "dois peões em d4/e4"
          : centerPawns === 1
            ? "um peão em d4/e4"
            : "nenhum peão em d4/e4",
    },
    {
      key: "knights",
      label: "Cavalos",
      state: knights === 2 ? "ok" : "pending",
      detail: `${knights} de 2 saíram de b1/g1`,
    },
    {
      key: "bishops",
      label: "Bispos",
      state: bishops === 2 ? "ok" : "pending",
      detail: `${bishops} de 2 saíram de c1/f1`,
    },
    {
      key: "castle",
      label: "Roque",
      state: castled ? "ok" : moveNumber >= 6 ? "warn" : "pending",
      detail: castled ? "rei já está seguro" : "rei ainda no centro",
    },
  ];

  if (queenEarly) {
    items.push({
      key: "queen",
      label: "Dama",
      state: "warn",
      detail: "saiu muito cedo",
    });
  }
  if (repeats >= 2) {
    items.push({
      key: "repeats",
      label: "Repetições",
      state: "warn",
      detail: "mesma peça movida várias vezes",
    });
  }

  const notes = [
    `Abertura, lance ${moveNumber} das brancas:`,
    `peões no centro (d4/e4): ${centerPawns}/2;`,
    `cavalos desenvolvidos: ${knights}/2;`,
    `bispos desenvolvidos: ${bishops}/2;`,
    `roque: ${castled ? "feito" : "não feito"};`,
    `dama fora de casa cedo: ${queenEarly ? "sim" : "não"};`,
    `peças brancas não peões movidas mais de uma vez: ${repeats}.`,
  ].join(" ");

  return { inWindow, moveNumber, items, notes, repeats, centerPawns };
}

export function renderOpening(game, { panel, list, hidden = false }) {
  const info = evaluateOpening(game);
  const show = Boolean(info && info.inWindow && !hidden);

  panel.hidden = !show;
  if (!show) {
    list.replaceChildren();
    return;
  }

  list.replaceChildren();
  for (const item of info.items) {
    const li = document.createElement("li");
    li.dataset.state = item.state;
    li.className = "opening-item";

    const icon = document.createElement("span");
    icon.className = "opening-icon";
    icon.setAttribute("aria-hidden", "true");
    icon.textContent = item.state === "ok" ? "✓" : item.state === "warn" ? "!" : "•";

    const text = document.createElement("span");
    const label = document.createElement("strong");
    label.textContent = item.label;
    const detail = document.createElement("span");
    detail.className = "opening-detail";
    detail.textContent = ` — ${item.detail}`;
    text.append(label, detail);

    li.append(icon, text);
    list.append(li);
  }
}

export function openingNotes(game) {
  const info = evaluateOpening(game);
  if (!info || !info.inWindow) return null;
  return info.notes;
}
