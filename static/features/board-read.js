// Camada de leitura do tabuleiro: peças soltas, peças mal defendidas,
// casas atacadas por cada lado e zona central. Tudo calculado no navegador
// com o chess.js, sem chamadas ao backend.

const FILES = ["a", "b", "c", "d", "e", "f", "g", "h"];
const RANKS = ["1", "2", "3", "4", "5", "6", "7", "8"];
const ALL_SQUARES = FILES.flatMap((file) => RANKS.map((rank) => `${file}${rank}`));

const PIECE_VALUES = { p: 1, n: 3, b: 3, r: 5, q: 9, k: 100 };

export const CENTER_SQUARES = Object.freeze(["d4", "e4", "d5", "e5"]);

const BRUSH = Object.freeze({
  loose: "loose",
  hanging: "hanging",
  attackedWhite: "attackedWhite",
  attackedBlack: "attackedBlack",
  center: "centerZone",
});

function pieceValue(piece) {
  return PIECE_VALUES[piece?.type] ?? 0;
}

function minAttackerValue(game, square, color) {
  let minimum = Infinity;
  for (const from of game.attackers(square, color)) {
    const piece = game.get(from);
    if (piece) minimum = Math.min(minimum, pieceValue(piece));
  }
  return minimum;
}

// Se é a vez dessa peça e ela pode capturar de graça o atacante mais barato
// (peça atacante sem defesa), ela não está perdida agora: ela toma primeiro.
function canTakeAttackerFirst(game, square, piece) {
  if (piece.color !== game.turn()) return false;
  const enemyColor = piece.color === "w" ? "b" : "w";

  for (const from of game.attackers(square, enemyColor)) {
    const attacker = game.get(from);
    if (!attacker) continue;
    const attackerDefended = game.attackers(from, enemyColor).length > 0;
    if (attackerDefended) continue;
    const canCapture = game
      .moves({ square, verbose: true })
      .some((move) => move.to === from);
    if (canCapture && pieceValue(attacker) >= pieceValue(piece)) return true;
  }
  return false;
}

/**
 * Classifica as peças em duas categorias que não se sobrepõem:
 * - "hanging": está atacada e não tem defesa suficiente (vale perder material);
 * - "loose": não tem nenhum defensor, mas também não está sendo atacada agora.
 * Peças defendidas ou sem risco não entram em nenhuma das listas.
 */
export function readBoard(game) {
  const loose = [];
  const hanging = [];

  for (const square of ALL_SQUARES) {
    const piece = game.get(square);
    if (!piece || piece.type === "k") continue;

    const ownDefenders = game.attackers(square, piece.color).length;
    const enemyColor = piece.color === "w" ? "b" : "w";
    const enemies = game.attackers(square, enemyColor).length;

    if (enemies === 0) {
      // Peças sem defensor dentro da própria base (peões, torres ainda na
      // primeira fila) são normais e não são um alerta; só sinalizamos peças
      // soltas que já saíram das duas filas iniciais.
      const rank = Number(square[1]);
      const inHomeArea = piece.color === "w" ? rank <= 2 : rank >= 7;
      if (ownDefenders === 0 && !inHomeArea) loose.push(square);
      continue;
    }

    if (canTakeAttackerFirst(game, square, piece)) continue;

    if (ownDefenders === 0) {
      hanging.push(square);
      continue;
    }

    // Há defesa, mas o atacante mais barato vale menos que a peça e que o
    // defensor mais barato: trocar custa material (ex.: peão atacando dama
    // defendida pelo rei).
    const cheapestEnemy = minAttackerValue(game, square, enemyColor);
    const cheapestDefender = minAttackerValue(game, square, piece.color);
    if (
      cheapestEnemy < pieceValue(piece) &&
      cheapestEnemy < cheapestDefender
    ) {
      hanging.push(square);
    }
  }

  const attackedWhite = [];
  const attackedBlack = [];
  for (const square of ALL_SQUARES) {
    if (game.attackers(square, "w").length) attackedWhite.push(square);
    if (game.attackers(square, "b").length) attackedBlack.push(square);
  }

  return { loose, hanging, attackedWhite, attackedBlack };
}

function createBoardRead({ getGame, redraw }) {
  const toggles = {
    risk: document.querySelector("#read-risk"),
    attackedMine: document.querySelector("#read-attacked-mine"),
    attackedTheirs: document.querySelector("#read-attacked-theirs"),
    center: document.querySelector("#read-center"),
  };

  let cachedFen = null;
  let cachedRead = null;

  function readings() {
    const game = getGame();
    if (!game) return null;
    const fen = game.fen();
    if (fen !== cachedFen) {
      cachedRead = readBoard(game);
      cachedFen = fen;
    }
    return cachedRead;
  }

  function anyEnabled() {
    return Object.values(toggles).some((input) => input?.checked);
  }

  function shapes() {
    if (!anyEnabled()) return [];
    const read = readings();
    if (!read) return [];

    const result = [];
    if (toggles.attackedMine?.checked) {
      for (const square of read.attackedWhite) {
        result.push({ orig: square, brush: BRUSH.attackedWhite });
      }
    }
    if (toggles.attackedTheirs?.checked) {
      for (const square of read.attackedBlack) {
        result.push({ orig: square, brush: BRUSH.attackedBlack });
      }
    }
    if (toggles.center?.checked) {
      for (const square of CENTER_SQUARES) {
        result.push({ orig: square, brush: BRUSH.center });
      }
    }
    if (toggles.risk?.checked) {
      for (const square of read.loose) {
        result.push({ orig: square, brush: BRUSH.loose });
      }
      for (const square of read.hanging) {
        result.push({ orig: square, brush: BRUSH.hanging });
      }
    }
    return result;
  }

  for (const input of Object.values(toggles)) {
    input?.addEventListener("change", () => {
      cachedFen = null;
      redraw();
    });
  }

  return { shapes, readings };
}

let boardRead = null;

export function initBoardRead(options) {
  boardRead = createBoardRead(options);
  return boardRead;
}

export function boardReadShapes() {
  return boardRead ? boardRead.shapes() : [];
}

export function boardReadData() {
  return boardRead ? boardRead.readings() : null;
}
