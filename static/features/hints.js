// Dicas progressivas (1: plano, 2: peça/setor, 3: lance descrito por extenso).
// Uma requisição MultiPV por posição; os três níveis são revelados um a um.

const MAX_LEVEL = 3;

export function initHints({ getGame, canAsk }) {
  const button = document.querySelector("#hint-button");
  const levelLabel = document.querySelector("#hint-level");
  const textBox = document.querySelector("#hint-text");

  let payload = null;
  let positionFen = null;
  let level = 0;
  let busy = false;

  function renderHint() {
    const entry = payload?.hints?.[String(level)] ?? null;
    textBox.hidden = !entry;
    textBox.dataset.state = entry?.state ?? "";
    textBox.textContent = entry?.text ?? "";
    levelLabel.textContent = entry ? `Dica ${level}/${MAX_LEVEL}` : "";
  }

  function reset() {
    payload = null;
    level = 0;
    renderHint();
  }

  async function requestHints() {
    const game = getGame();
    if (!game || busy) return;

    busy = true;
    button.disabled = true;
    button.textContent = "Pensando…";
    textBox.hidden = false;
    textBox.dataset.state = "info";
    textBox.textContent = "O Stockfish está escolhendo as melhores ideias…";

    try {
      const response = await fetch("/hints", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ fen: game.fen() }),
      });
      if (!response.ok) {
        const data = await response.json().catch(() => null);
        throw new Error(
          typeof data?.detail === "string"
            ? data.detail
            : `Falha ao pedir dica (HTTP ${response.status}).`,
        );
      }
      payload = await response.json();
      positionFen = payload.fen ?? game.fen();
      level = 0;
      advance();
    } catch (error) {
      payload = null;
      textBox.hidden = false;
      textBox.dataset.state = "warn";
      textBox.textContent = error.message;
      levelLabel.textContent = "";
    } finally {
      busy = false;
      button.textContent = "Dica";
      sync();
    }
  }

  function advance() {
    if (!payload) return;
    level = level >= MAX_LEVEL ? 1 : level + 1;
    if (!payload.hints?.[String(level)]) {
      level = 1;
    }
    renderHint();
  }

  function sync() {
    const game = getGame();
    const currentFen = game?.fen() ?? null;

    if (currentFen !== positionFen) {
      positionFen = currentFen;
      reset();
    }

    button.disabled = busy || !game || !canAsk();
  }

  button.addEventListener("click", () => {
    const game = getGame();
    if (!game) return;
    if (payload && positionFen === game.fen()) {
      advance();
    } else {
      void requestHints();
    }
  });

  sync();
  return { sync };
}
