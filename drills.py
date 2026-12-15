"""Catálogo de exercícios guiados (mates básicos e táticas) por FEN.

Cada exercício é uma posição isolada em que o aluno joga de brancas. O
frontend carrega a posição no tabuleiro, sem gravar partida no SQLite, e
verifica o objetivo depois de cada lance.
"""

from __future__ import annotations

import chess

# kind "checkmate": o exercício só termina quando o lance der xeque-mate.
# kind "best": o exercício termina quando o lance estiver em `accepted` ou
# quando o Stockfish classificar o lance como Excelente (perda <= 20 cp).

DRILLS: list[dict[str, object]] = [
    {
        "id": "mate-dama",
        "name": "Dama e rei contra rei",
        "category": "mate",
        "kind": "checkmate",
        "fen": "8/8/8/4k3/8/8/8/3QK3 w - - 0 1",
        "objective": (
            "Dê xeque-mate com a dama. Encoste o rei branco para tirar casas "
            "do rei preto e use a dama para encurralá-lo na borda."
        ),
        "tips": [
            "Primeiro leve o rei branco para perto do rei preto.",
            "A dama precisa de uma casa de folga: não a cole no rei adversário.",
            "O mate acontece com o rei preto na borda, sem casas e em xeque.",
        ],
    },
    {
        "id": "mate-torre",
        "name": "Torre e rei contra rei",
        "category": "mate",
        "kind": "checkmate",
        "fen": "8/8/8/4k3/8/8/8/3RK3 w - - 0 1",
        "objective": (
            "Dê xeque-mate com a torre. Use o rei branco para empurrar o rei "
            "preto até a borda e corte as casas com a torre."
        ),
        "tips": [
            "A torre corta uma fileira inteira: coloque-a a um salto do rei preto.",
            "Traga o rei branco para perto até o rei preto ficar sem casas.",
        ],
    },
    {
        "id": "mate-escada",
        "name": "Mate escada com duas torres",
        "category": "mate",
        "kind": "checkmate",
        "fen": "8/8/8/8/7k/8/R7/1R2K3 w - - 0 1",
        "objective": (
            "Dê xeque-mate usando as duas torres como degraus de escada, "
            "empurrando o rei preto para a borda."
        ),
        "tips": [
            "Uma torre dá xeque na fileira onde o rei está; a outra cobre a fileira seguinte.",
            "O rei branco não precisa se aproximar neste mate.",
        ],
    },
    {
        "id": "mate-fundo",
        "name": "Mate do fundo (mate em 1)",
        "category": "mate",
        "kind": "checkmate",
        "fen": "6k1/5ppp/8/8/8/8/5PPP/3R2K1 w - - 0 1",
        "objective": (
            "Dê xeque-mate em um lance. Repare que os próprios peões pretos "
            "trancam a fuga do rei."
        ),
        "tips": [
            "O rei preto não tem casa de fuga: os peões dele bloqueiam.",
            "Uma torre entrando na última fileira dá xeque e não pode ser capturada.",
        ],
    },
    {
        "id": "tatica-garfo",
        "name": "Garfo de cavalo",
        "category": "tactic",
        "kind": "best",
        "fen": "r3k3/8/8/3N4/8/8/P7/4K3 w - - 0 1",
        "objective": (
            "Encontre o lance de cavalo que ataca o rei e a torre ao mesmo "
            "tempo. Depois do xeque, o cavalo captura a torre."
        ),
        "tips": [
            "Um garfo ataca duas peças com uma só peça.",
            "O xeque obriga o rei a sair antes de você capturar a torre.",
        ],
        "accepted": ["d5c7"],
    },
    {
        "id": "tatica-cravada",
        "name": "Cravada na frente do rei",
        "category": "tactic",
        "kind": "best",
        "fen": "4k3/4q3/8/8/8/8/8/R3RK2 w - - 0 1",
        "objective": (
            "A dama preta está cravada na frente do próprio rei. Capture-a: "
            "mesmo que o rei recupere a torre, você ganha dama por torre."
        ),
        "tips": [
            "Peça cravada não pode sair da linha sem expor o rei.",
            "Trocar torre por dama é um ótimo negócio.",
        ],
        "accepted": ["e1e7"],
    },
    {
        "id": "tatica-raio-x",
        "name": "Raio X (espeto)",
        "category": "tactic",
        "kind": "best",
        "fen": "4k3/8/8/8/8/8/4q3/4RK2 w - - 0 1",
        "objective": (
            "A dama preta está na mesma coluna do rei, mas na frente dele. "
            "Capture a dama com a torre: o rei está longe demais para recuperar."
        ),
        "tips": [
            "No espeto, a peça valiosa está na frente e a menos valiosa atrás.",
            "A torre ataca ao longo da coluna inteira.",
        ],
        "accepted": ["e1e2"],
    },
    {
        "id": "tatica-pendurada",
        "name": "Peça pendurada",
        "category": "tactic",
        "kind": "best",
        "fen": "4k3/8/8/3q4/4B3/8/8/4K2R w - - 0 1",
        "objective": (
            "Há uma peça preta sem nenhum defensor. Capture-a com o bispo."
        ),
        "tips": [
            "Antes de mover, procure peças do adversário que ninguém protege.",
            "O bispo anda nas diagonais.",
        ],
        "accepted": ["e4d5"],
    },
]


def _validate_drill(drill: dict[str, object]) -> None:
    drill_id = drill.get("id")
    if not isinstance(drill_id, str) or not drill_id:
        raise ValueError(f"Exercício sem id válido: {drill!r}")

    try:
        board = chess.Board(str(drill["fen"]))
    except (KeyError, ValueError) as exc:
        raise ValueError(f"FEN inválido no exercício {drill_id}") from exc

    if not board.is_valid():
        raise ValueError(f"Posição ilegal no exercício {drill_id}")
    if board.turn != chess.WHITE:
        raise ValueError(
            f"O exercício {drill_id} precisa começar com as brancas a jogar"
        )
    if board.is_game_over():
        raise ValueError(f"O exercício {drill_id} já está terminado")

    kind = drill.get("kind")
    if kind not in {"checkmate", "best"}:
        raise ValueError(f"Tipo de objetivo inválido em {drill_id}: {kind!r}")

    accepted = drill.get("accepted") or []
    if kind == "best" and not accepted:
        raise ValueError(f"Exercício de tática {drill_id} sem lance aceito")
    if not isinstance(accepted, list):
        raise ValueError(f"Lista de lances aceitos inválida em {drill_id}")
    for uci in accepted:
        try:
            move = chess.Move.from_uci(str(uci))
        except ValueError as exc:
            raise ValueError(f"Lance aceito inválido em {drill_id}: {uci!r}") from exc
        if move not in board.legal_moves:
            raise ValueError(
                f"Lance aceito {uci!r} não é legal em {drill_id}"
            )


def validate_catalog() -> None:
    """Valida todo o catálogo; usado pelos testes e na importação do módulo."""
    seen: set[str] = set()
    for drill in DRILLS:
        _validate_drill(drill)
        drill_id = str(drill["id"])
        if drill_id in seen:
            raise ValueError(f"Id de exercício repetido: {drill_id}")
        seen.add(drill_id)


def list_drills() -> list[dict[str, object]]:
    """Cópia rasa do catálogo público (sem mutar a lista original)."""
    return [
        {
            "id": drill["id"],
            "name": drill["name"],
            "category": drill["category"],
            "kind": drill["kind"],
            "fen": drill["fen"],
            "objective": drill["objective"],
            "tips": list(drill.get("tips") or []),
            "accepted": list(drill.get("accepted") or []),
        }
        for drill in DRILLS
    ]


validate_catalog()
