"""Dicas progressivas em português a partir de uma análise MultiPV do Stockfish.

O nível 1 fala do plano sem nomear peças; o nível 2 aponta a peça e o setor; o
nível 3 descreve o lance por extenso, no mesmo estilo da Lousa do treinador
(peça, casa de origem, casa de destino e motivo), sem notação SAN seca.
"""

from __future__ import annotations

from typing import Any

import chess
import chess.engine

MATE_SCORE = 100_000

PIECE_NAMES = {
    chess.PAWN: "peão",
    chess.KNIGHT: "cavalo",
    chess.BISHOP: "bispo",
    chess.ROOK: "torre",
    chess.QUEEN: "dama",
    chess.KING: "rei",
}

ARTICLES = {
    chess.PAWN: "o",
    chess.KNIGHT: "o",
    chess.BISHOP: "o",
    chess.ROOK: "a",
    chess.QUEEN: "a",
    chess.KING: "o",
}

PIECE_VALUES = {
    chess.PAWN: 1,
    chess.KNIGHT: 3,
    chess.BISHOP: 3,
    chess.ROOK: 5,
    chess.QUEEN: 9,
    chess.KING: 100,
}

CENTER = {chess.D4, chess.E4, chess.D5, chess.E5}


FEMININE_PIECES = {chess.ROOK, chess.QUEEN}


def _color_name(piece: chess.Piece) -> str:
    if piece.piece_type in FEMININE_PIECES:
        return "branca" if piece.color == chess.WHITE else "preta"
    return "branco" if piece.color == chess.WHITE else "preto"


def _piece_name(piece: chess.Piece) -> str:
    return PIECE_NAMES.get(piece.piece_type, "peça")


def _score_label(score: chess.engine.PovScore) -> dict[str, Any]:
    white = score.pov(chess.WHITE)
    if white.is_mate():
        mate = white.mate()
        return {
            "type": "mate",
            "value": mate,
            "label": f"#{mate}",
            "cp": 1000 if mate > 0 else -1000,
        }
    cp = white.score()
    return {
        "type": "cp",
        "value": cp,
        "label": f"{cp / 100:+.2f}",
        "cp": cp,
    }


def _line_san(board: chess.Board, pv: list[chess.Move], limit: int = 6) -> list[str]:
    copy = board.copy(stack=False)
    result: list[str] = []
    for move in pv[:limit]:
        if move not in copy.legal_moves:
            break
        result.append(copy.san(move))
        copy.push(move)
    return result


def parse_multipv(
    board: chess.Board,
    infos: dict[str, Any] | list[dict[str, Any]],
    limit: int = 3,
) -> list[dict[str, Any]]:
    """Normaliza a resposta do Stockfish com MultiPV em uma lista ordenada.

    `engine.analyse(..., multipv=3)` devolve uma lista, mas algumas builds
    devolvem um único dicionário quando só há uma linha. Este parser aceita as
    duas formas, ordena por rank e descarta linhas incompletas.
    """
    entries = infos if isinstance(infos, list) else [infos]
    parsed: list[dict[str, Any]] = []

    for index, info in enumerate(entries):
        if not isinstance(info, dict):
            continue
        score = info.get("score")
        pv = info.get("pv") or []
        if not isinstance(score, chess.engine.PovScore) or not pv:
            continue
        move = pv[0]
        if move not in board.legal_moves:
            continue
        san = board.san(move)
        evaluation = _score_label(score)
        parsed.append(
            {
                "rank": int(info.get("multipv") or index + 1),
                "uci": move.uci(),
                "san": san,
                "eval": evaluation["label"],
                "cp": evaluation["cp"],
                "mate": evaluation["value"] if evaluation["type"] == "mate" else None,
                "pv_san": _line_san(board, pv),
                "pv": [item.uci() for item in pv[:6]],
            }
        )

    parsed.sort(key=lambda item: item["rank"])
    return parsed[:limit]


def describe_move(board: chess.Board, move: chess.Move) -> str:
    """Descreve um lance por extenso, no estilo da Lousa do treinador."""
    piece = board.piece_at(move.from_square)
    if piece is None:
        return chess.square_name(move.to_square)

    color = _color_name(piece)
    origin = chess.square_name(move.from_square)
    destination = chess.square_name(move.to_square)

    if board.is_castling(move):
        side = "pequeno" if chess.square_file(move.to_square) == 6 else "grande"
        text = f"rei {color} faz o {side} roque"
    elif board.is_capture(move):
        captured = board.piece_at(move.to_square)
        if captured is None:  # en passant
            captured = chess.Piece(chess.PAWN, not piece.color)
        target = f"{_piece_name(captured)} {_color_name(captured)}"
        text = (
            f"{_piece_name(piece)} {color} de {origin} captura {target} "
            f"em {destination}"
        )
    elif piece.piece_type == chess.PAWN:
        step = abs(move.to_square - move.from_square)
        if step >= 16:
            text = (
                f"peão {color} de {origin} avança duas casas até {destination}"
            )
        else:
            text = f"peão {color} de {origin} avança para {destination}"
    else:
        text = f"{_piece_name(piece)} {color} de {origin} vai para {destination}"

    if move.promotion:
        promoted = chess.Piece(move.promotion, piece.color)
        text += f" e vira {_piece_name(promoted)}"

    after = board.copy(stack=False)
    after.push(move)
    if after.is_checkmate():
        text += " e dá xeque-mate"
    elif after.is_check():
        text += " e dá xeque"

    return text


def _attacked_valuable(board_after: chess.Board, square: chess.Square) -> str | None:
    piece = board_after.piece_at(square)
    if piece is None:
        return None
    for target in board_after.attacks(square):
        victim = board_after.piece_at(target)
        if victim is None or victim.color == piece.color:
            continue
        if victim.piece_type in (chess.QUEEN, chess.ROOK):
            return (
                f"ataca {ARTICLES[victim.piece_type]} "
                f"{_piece_name(victim)} {_color_name(victim)}"
            )
    return None


def move_reasons(board: chess.Board, move: chess.Move) -> list[str]:
    after = board.copy(stack=False)
    after.push(move)
    piece = board.piece_at(move.from_square)
    reasons: list[str] = []

    if board.is_castling(move):
        reasons.append("põe o rei em segurança")
    elif board.is_capture(move):
        reasons.append("ganha material")

    if piece is not None:
        home_rank = 0 if piece.color == chess.WHITE else 7
        if (
            piece.piece_type in (chess.KNIGHT, chess.BISHOP)
            and chess.square_rank(move.from_square) == home_rank
        ):
            reasons.append("desenvolve uma peça")
        if move.to_square in CENTER:
            reasons.append("ocupa o centro")
        attacked = _attacked_valuable(after, move.to_square)
        if attacked:
            reasons.append(attacked)

    if not reasons and not after.is_check():
        reasons.append("melhora a posição")
    return reasons[:3]


def _sector(square: chess.Square) -> str:
    file_index = chess.square_file(square)
    if file_index <= 2:
        area = "ala da dama"
    elif file_index >= 5:
        area = "ala do rei"
    else:
        area = "centro"
    side = "no seu lado" if chess.square_rank(square) <= 3 else "no lado adversário"
    return f"na {area}, {side}" if area != "centro" else f"no centro, {side}"


def _general_plan(board: chess.Board, move: chess.Move) -> str:
    after = board.copy(stack=False)
    after.push(move)
    piece = board.piece_at(move.from_square)

    if after.is_checkmate():
        return "Existe xeque-mate disponível: procure o lance que prende o rei adversário."
    if after.is_check():
        return "Há um xeque forte disponível: procure um lance que ataque o rei adversário."
    if board.is_castling(move):
        return "Coloque o rei em segurança: o roque parece ser o melhor plano."
    if board.is_capture(move):
        return "Há material para ganhar: procure uma captura que não possa ser recuperada."
    if piece is not None and piece.piece_type in (chess.KNIGHT, chess.BISHOP):
        home_rank = 0 if piece.color == chess.WHITE else 7
        if chess.square_rank(move.from_square) == home_rank:
            return "Desenvolva uma peça menor e dispute o centro do tabuleiro."
    if piece is not None and piece.piece_type == chess.PAWN and move.to_square in CENTER:
        return "Dispute o centro com um peão, abrindo caminho para as peças."
    return (
        "Melhore sua posição com calma: mantenha as peças protegidas e "
        "dispute o centro antes de atacar."
    )


def _hanging_pieces(board: chess.Board, color: chess.Color) -> list[str]:
    result: list[str] = []
    for square, piece in board.piece_map().items():
        if piece.color != color or piece.piece_type == chess.KING:
            continue
        enemies = board.attackers(not color, square)
        if not enemies:
            continue
        defenders = board.attackers(color, square)
        if PIECE_VALUES.get(piece.piece_type, 99) < 3:
            continue
        if not defenders:
            result.append(chess.square_name(square))
            continue
        cheapest_enemy = min(
            PIECE_VALUES.get(board.piece_at(sq).piece_type, 99)
            for sq in enemies
            if board.piece_at(sq)
        )
        if cheapest_enemy < PIECE_VALUES.get(piece.piece_type, 99) and cheapest_enemy < min(
            PIECE_VALUES.get(board.piece_at(sq).piece_type, 99)
            for sq in defenders
            if board.piece_at(sq)
        ):
            result.append(chess.square_name(square))
    return result


def build_hints(board: chess.Board, lines: list[dict[str, Any]]) -> dict[str, dict[str, str]]:
    if not lines:
        return {
            "1": {
                "text": "Não há lance disponível nesta posição.",
                "state": "warn",
            }
        }

    best = lines[0]
    move = chess.Move.from_uci(best["uci"])
    piece = board.piece_at(move.from_square)
    piece_label = (
        f"{_piece_name(piece)} {_color_name(piece)}" if piece else "peça"
    )

    plan = _general_plan(board, move)
    threats = _hanging_pieces(board, board.turn)
    if threats:
        plan += (
            " Cuidado: há uma peça sua atacada sem defesa suficiente "
            f"(casa {threats[0]})."
        )

    feminine = bool(
        piece and piece.piece_type in (chess.ROOK, chess.QUEEN)
    )
    prefix = "na" if feminine else "no"
    pronoun = "ela" if feminine else "ele"
    level2 = (
        f"Repare {prefix} {piece_label}: {pronoun} tem uma jogada "
        f"promissora {_sector(move.to_square)}."
    )
    if board.is_capture(move):
        level2 += " Ali há uma peça adversária que pode ser capturada."
    if len(lines) > 1:
        level2 += (
            " Existe mais de uma ideia boa; a segunda fica "
            f"{_sector(chess.Move.from_uci(lines[1]['uci']).to_square)}."
        )

    description = describe_move(board, move)
    reasons = move_reasons(board, move)
    level3 = description
    if reasons:
        reason_text = (
            reasons[0]
            if len(reasons) == 1
            else ", ".join(reasons[:-1]) + f" e {reasons[-1]}"
        )
        level3 += f": {reason_text}."
    else:
        level3 += "."

    return {
        "1": {"text": plan, "state": "info"},
        "2": {"text": level2, "state": "info"},
        "3": {"text": level3, "state": "info"},
    }


def empty_payload(board: chess.Board) -> dict[str, Any]:
    if board.is_checkmate():
        text = "A posição já é xeque-mate: não há lance a sugerir."
    elif board.is_game_over():
        text = "A partida já terminou em empate: não há lance a sugerir."
    else:
        text = "Não há lances legais nesta posição."
    return {
        "fen": board.fen(),
        "turn": "white" if board.turn == chess.WHITE else "black",
        "game_over": True,
        "lines": [],
        "hints": {"1": {"text": text, "state": "warn"}},
    }


def build_payload(board: chess.Board, lines: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "fen": board.fen(),
        "turn": "white" if board.turn == chess.WHITE else "black",
        "game_over": False,
        "lines": lines,
        "hints": build_hints(board, lines),
    }
