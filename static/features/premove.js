// Modo pensar: checklist socrático antes de confirmar um lance. Só usa dados
// objetivos do chess.js (xeques, capturas, peças sem defesa, ameaça do último
// lance do bot). Nunca revela o melhor lance do Stockfish.

import { readBoard } from "./board-read.js";

const THINK_MODE_KEY = "xadrez-think-mode";
const FILES = ["a", "b", "c", "d", "e", "f", "g", "h"];

const PIECE_NAMES = {
  p: "peão",
  n: "cavalo",
  b: "bispo",
  r: "torre",
  q: "dama",
  k: "rei",
};

function possessive(piece) {
  return piece && (piece.type === "r" || piece.type === "q") ? "sua" : "seu";
}

function pieceLabel(game, square) {
  const piece = game.get(square);
  if (!piece) return square;
  return `${PIECE_NAMES[piece.type] ?? "peça"} em ${square}`;
}

// chess.js 1.4 não expõe as casas atacadas por uma peça; calculamos aqui.
export function attackedSquares(game, square) {
  const piece = game.get(square);
  if (!piece) return [];

  const file = FILES.indexOf(square[0]);
  const rank = Number(square[1]) - 1;
  const result = [];

  const add = (f, r) => {
    if (f < 0 || f > 7 || r < 0 || r > 7) return;
    result.push(`${FILES[f]}${r + 1}`);
  };
  const ray = (df, dr) => {
    let f = file + df;
    let r = rank + dr;
    while (f >= 0 && f <= 7 && r >= 0 && r <= 7) {
      const target = `${FILES[f]}${r + 1}`;
      result.push(target);
      if (game.get(target)) break;
      f += df;
      r += dr;
    }
  };

  const straight = [
    [1, 0],
    [-1, 0],
    [0, 1],
    [0, -1],
  ];
  const diagonal = [
    [1, 1],
    [1, -1],
    [-1, 1],
    [-1, -1],
  ];

  if (piece.type === "n") {
    for (const [df, dr] of [
      [1, 2],
      [2, 1],
      [-1, 2],
      [-2, 1],
      [1, -2],
      [2, -1],
      [-1, -2],
      [-2, -1],
    ]) {
      add(file + df, rank + dr);
    }
  } else if (piece.type === "k") {
    for (const [df, dr] of [...straight, ...diagonal]) add(file + df, rank + dr);
  } else if (piece.type === "p") {
    const direction = piece.color === "w" ? 1 : -1;
    add(file - 1, rank + direction);
    add(file + 1, rank + direction);
  } else {
    if (piece.type === "b" || piece.type === "q") {
      for (const [df, dr] of diagonal) ray(df, dr);
    }
    if (piece.type === "r" || piece.type === "q") {
      for (const [df, dr] of straight) ray(df, dr);
    }
  }

  return result;
}

function undefendedOwnPieces(game) {
  const read = readBoard(game);
  const color = game.turn();
  const seen = new Set([...read.loose, ...read.hanging]);
  return [...seen]
    .filter((square) => game.get(square)?.color === color)
    .map((square) => ({ square, hanging: read.hanging.includes(square) }));
}

function lastMoveThreat(game) {
  const history = game.history({ verbose: true });
  const last = history[history.length - 1];
  if (!last) return null;

  const threatened = attackedSquares(game, last.to)
    .filter((square) => game.get(square)?.color === "w")
    .map((square) => ({
      square,
      undefended: game.attackers(square, "w").length === 0,
    }));

  return { move: last, threatened };
}

export function buildChecklist(game, pending = null) {
  const items = [];
  const moves = game.moves({ verbose: true });

  if (pending) {
    const clone = new (game.constructor)(game.fen());
    let moved = null;
    try {
      moved = clone.move({
        from: pending.from,
        to: pending.to,
        promotion: pending.promotion,
      });
    } catch {
      moved = null;
    }

    if (moved) {
      const attackers = clone.attackers(pending.to, "b").length;
      const defenders = clone.attackers(pending.to, "w").length;
      const piece = clone.get(pending.to);
      const owner = piece ? possessive(piece) : "seu";
      const label = piece
        ? `${owner} ${PIECE_NAMES[piece.type]} em ${pending.to}`
        : pending.to;

      if (attackers === 0) {
        items.push({
          state: "ok",
          text: `Depois do lance, ${label} não fica em risco: ninguém ataca essa casa.`,
        });
      } else if (defenders === 0) {
        items.push({
          state: "warn",
          text: `Cuidado: ${label} fica sob ataque de ${attackers} peça(s) e sem defesa.`,
        });
      } else {
        items.push({
          state: attackers > defenders ? "warn" : "info",
          text: `Atenção: ${label} fica sob ataque de ${attackers} peça(s), com ${defenders} defesa(s).`,
        });
      }
    }
  }

  const checks = moves.filter(
    (move) => move.san.includes("+") || move.san.includes("#"),
  );
  items.push({
    state: checks.length ? "info" : "muted",
    text: checks.length
      ? `Há ${checks.length} lance(s) que dão xeque. Todos entram no seu cálculo?`
      : "Nenhum lance seu dá xeque agora.",
  });

  const captures = moves.filter(
    (move) => move.flags.includes("c") || move.flags.includes("e"),
  );
  if (captures.length) {
    const targets = [
      ...new Set(
        captures.map((move) => {
          const captured = game.get(move.to);
          return PIECE_NAMES[captured?.type ?? "p"] ?? "peça";
        }),
      ),
    ];
    items.push({
      state: "info",
      text: `Há ${captures.length} captura(s) disponível(is): ${targets.join(", ")}. Nenhuma delas é uma armadilha?`,
    });
  } else {
    items.push({ state: "muted", text: "Não há capturas disponíveis agora." });
  }

  const undefended = undefendedOwnPieces(game);
  if (undefended.length) {
    const labels = undefended
      .slice(0, 3)
      .map(
        (item) =>
          `${pieceLabel(game, item.square)}${item.hanging ? " (atacada)" : ""}`,
      );
    const extra =
      undefended.length > 3 ? ` e mais ${undefended.length - 3}` : "";
    items.push({
      state: undefended.some((item) => item.hanging) ? "warn" : "info",
      text: `Peças suas sem defesa suficiente: ${labels.join(", ")}${extra}.`,
    });
  } else {
    items.push({ state: "ok", text: "Todas as suas peças estão protegidas." });
  }

  const threat = lastMoveThreat(game);
  if (threat?.threatened.length) {
    const labels = threat.threatened
      .slice(0, 3)
      .map(
        (item) =>
          `${pieceLabel(game, item.square)}${item.undefended ? " (sem defesa)" : ""}`,
      );
    items.push({
      state: threat.threatened.some((item) => item.undefended) ? "warn" : "info",
      text: `O último lance do oponente (${threat.move.san}) ataca ${labels.join(", ")}. O que ele pretende?`,
    });
  } else if (threat) {
    items.push({
      state: "ok",
      text: `O último lance do oponente (${threat.move.san}) não ataca nenhuma peça sua.`,
    });
  }

  return items;
}

export function initThinkMode({ getGame, canAsk }) {
  const toggle = document.querySelector("#think-mode");
  const helpButton = document.querySelector("#think-help");
  const panel = document.querySelector("#premove-panel");
  const title = document.querySelector("#premove-title");
  const subtitle = document.querySelector("#premove-sub");
  const list = document.querySelector("#premove-list");
  const confirmButton = document.querySelector("#premove-confirm");
  const cancelButton = document.querySelector("#premove-cancel");

  let pending = null;
  let resolvePending = null;
  let openFen = null;

  toggle.checked = window.localStorage.getItem(THINK_MODE_KEY) === "1";
  toggle.addEventListener("change", () => {
    try {
      window.localStorage.setItem(THINK_MODE_KEY, toggle.checked ? "1" : "0");
    } catch {
      // Sem localStorage, o modo vale só para esta aba.
    }
  });

  function close() {
    panel.hidden = true;
    openFen = null;
    pending = null;
  }

  function render(game) {
    list.replaceChildren();
    for (const item of buildChecklist(game, pending)) {
      const li = document.createElement("li");
      li.dataset.state = item.state;
      li.className = "premove-item";
      const icon = document.createElement("span");
      icon.className = "premove-icon";
      icon.setAttribute("aria-hidden", "true");
      icon.textContent =
        item.state === "ok" ? "✓" : item.state === "warn" ? "!" : "•";
      const text = document.createElement("span");
      text.textContent = item.text;
      li.append(icon, text);
      list.append(li);
    }
  }

  function openPanel(game, { withMove }) {
    pending = withMove;
    openFen = game.fen();
    panel.hidden = false;
    confirmButton.hidden = !withMove;
    title.textContent = withMove ? "Antes de confirmar" : "Pense comigo";
    subtitle.hidden = false;
    subtitle.textContent = withMove
      ? "Responda mentalmente antes de confirmar. Nada foi enviado ao motor."
      : "Estas são pistas objetivas; a escolha continua sua.";
    cancelButton.textContent = withMove ? "Cancelar" : "Fechar";
    render(game);
    (withMove ? confirmButton : cancelButton).focus();
  }

  function resolve(value) {
    const done = resolvePending;
    resolvePending = null;
    close();
    done?.(value);
  }

  confirmButton.addEventListener("click", () => resolve(true));
  cancelButton.addEventListener("click", () => resolve(false));

  helpButton.addEventListener("click", () => {
    const game = getGame();
    if (!game) return;
    openPanel(game, { withMove: null });
  });

  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && !panel.hidden) {
      event.preventDefault();
      resolve(false);
    }
  });

  return {
    isEnabled() {
      return toggle.checked;
    },
    askMove({ from, to, promotion }) {
      const game = getGame();
      if (!game) return Promise.resolve(false);
      openPanel(game, { withMove: { from, to, promotion } });
      return new Promise((res) => {
        resolvePending = res;
      });
    },
    sync() {
      const game = getGame();
      helpButton.disabled = !game || !canAsk();
      if (!panel.hidden && openFen && game && game.fen() !== openFen) {
        // A posição mudou por fora (novo jogo, desfazer etc.): fecha sem
        // confirmar nada.
        resolve(false);
      }
    },
  };
}
