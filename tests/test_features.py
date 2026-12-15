"""Testes dos módulos de apoio aos exercícios e às dicas."""

from __future__ import annotations

import chess
import pytest

import drills


def test_catalogo_valido() -> None:
    drills.validate_catalog()


def test_todo_exercicio_tem_campos_obrigatorios() -> None:
    for drill in drills.list_drills():
        for field in ("id", "name", "category", "kind", "fen", "objective"):
            assert drill.get(field), f"{drill.get('id')} sem {field}"


def test_fens_legais_com_brancas_a_jogar() -> None:
    for drill in drills.list_drills():
        board = chess.Board(drill["fen"])
        assert board.is_valid(), drill["id"]
        assert board.turn == chess.WHITE, drill["id"]
        assert not board.is_game_over(), drill["id"]


def test_lances_aceitos_sao_legais_e_resolvem_algo() -> None:
    for drill in drills.list_drills():
        if drill["kind"] != "best":
            continue
        board = chess.Board(drill["fen"])
        assert drill["accepted"], drill["id"]
        for uci in drill["accepted"]:
            move = chess.Move.from_uci(uci)
            assert move in board.legal_moves, f"{drill['id']}: {uci}"
            after = board.copy(stack=False)
            after.push(move)
            assert not after.is_game_over() or after.is_checkmate(), drill["id"]


def test_exercicios_de_mate_sao_de_xeque_mate() -> None:
    mates = [d for d in drills.list_drills() if d["kind"] == "checkmate"]
    assert len(mates) >= 4
    assert {d["category"] for d in mates} == {"mate"}


def test_taticas_cobrem_garfo_cravada_espeto_e_pendurada() -> None:
    tactics = [d for d in drills.list_drills() if d["category"] == "tactic"]
    assert {d["id"] for d in tactics} == {
        "tatica-garfo",
        "tatica-cravada",
        "tatica-raio-x",
        "tatica-pendurada",
    }
    for drill in tactics:
        assert drill["kind"] == "best"
        assert drill["accepted"]


def test_fen_invalido_falha_na_validacao() -> None:
    with pytest.raises(ValueError):
        drills._validate_drill(
            {
                "id": "ruim",
                "kind": "best",
                "fen": "8/8/8/8/8/8/8/8 w - - 0 1",
                "accepted": ["e2e4"],
            }
        )


def test_lance_aceito_ilegal_falha_na_validacao() -> None:
    board = chess.Board()
    with pytest.raises(ValueError):
        drills._validate_drill(
            {
                "id": "ruim",
                "kind": "best",
                "fen": board.fen(),
                "accepted": ["e2e5"],
            }
        )


def test_list_drills_devolve_copia() -> None:
    first = drills.list_drills()
    first[0]["name"] = "alterado"
    first[0]["tips"].append("extra")
    second = drills.list_drills()
    assert second[0]["name"] != "alterado"
    assert "extra" not in second[0]["tips"]


# --- dicas (MultiPV) -------------------------------------------------------


def _info(multipv: int, uci: str, cp: int):
    import chess.engine

    return {
        "multipv": multipv,
        "score": chess.engine.PovScore(chess.engine.Cp(cp), chess.WHITE),
        "pv": [chess.Move.from_uci(uci)],
    }


def test_parse_multipv_ordena_por_rank() -> None:
    import hints

    board = chess.Board()
    infos = [_info(2, "d2d4", 10), _info(1, "e2e4", 30)]
    lines = hints.parse_multipv(board, infos)
    assert [line["rank"] for line in lines] == [1, 2]
    assert lines[0]["san"] == "e4"
    assert lines[0]["eval"] == "+0.30"


def test_parse_multipv_aceita_uma_unica_linha() -> None:
    import hints

    board = chess.Board()
    lines = hints.parse_multipv(board, _info(1, "e2e4", 25))
    assert len(lines) == 1
    assert lines[0]["uci"] == "e2e4"


def test_parse_multipv_descarta_linha_sem_pv() -> None:
    import hints

    board = chess.Board()
    sem_pv = {"multipv": 2, "score": None, "pv": []}
    lines = hints.parse_multipv(board, [_info(1, "e2e4", 20), sem_pv])
    assert [line["rank"] for line in lines] == [1]


def test_descricao_usa_peca_e_casas_sem_san() -> None:
    import hints

    board = chess.Board()
    text = hints.describe_move(board, chess.Move.from_uci("e2e4"))
    assert "peão branco" in text
    assert "e2" in text and "e4" in text
    assert " e4" not in text.replace("até e4", "")


def test_descricao_de_captura_e_roque() -> None:
    import hints

    capture = chess.Board("rnbqkbnr/ppp1pppp/8/3p4/4P3/8/PPPP1PPP/RNBQKBNR w KQkq - 0 2")
    text = hints.describe_move(capture, chess.Move.from_uci("e4d5"))
    assert "captura" in text and "peão preto" in text and "d5" in text

    castle = chess.Board("r1bqkbnr/pppp1ppp/2n5/4p3/2B1P3/5N2/PPPP1PPP/RNBQK2R w KQkq - 4 4")
    text = hints.describe_move(castle, chess.Move.from_uci("e1g1"))
    assert "pequeno roque" in text


def test_niveis_de_dica_ficam_progressivos() -> None:
    import hints

    board = chess.Board()
    lines = hints.parse_multipv(board, [_info(1, "e2e4", 30), _info(2, "g1f3", 20)])
    payload = hints.build_hints(board, lines)
    assert set(payload) == {"1", "2", "3"}
    assert "Nf3" not in payload["3"]["text"]
    assert "peão branco" in payload["2"]["text"]
    assert "ala do rei" in payload["2"]["text"]
    assert "peão branco" in payload["3"]["text"]


def test_dica_em_posicao_terminada() -> None:
    import hints

    board = chess.Board("7k/6Q1/6K1/8/8/8/8/8 b - - 0 1")
    assert board.is_checkmate()
    payload = hints.empty_payload(board)
    assert payload["game_over"] is True
    assert payload["lines"] == []
    assert "xeque-mate" in payload["hints"]["1"]["text"]


# --- chat com contexto do motor -------------------------------------------


def _chat_request(message: str = "como estou?") -> object:
    import main

    return main.ChatRequest(
        message=message,
        fen="rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq - 0 1",
        pgn="1. e4",
    )


def test_prompt_do_chat_inclui_avaliacao_atual_do_motor() -> None:
    import main

    prompt = main.build_trainer_prompt(
        _chat_request(),
        {
            "eval": "+0.35",
            "best_move": "e5",
            "best_move_uci": "e7e5",
            "pv": ["e5", "Nf3"],
            "alternatives": [{"san": "c5", "eval": "+0.20"}],
        },
    )
    assert "AVALIAÇÃO DO STOCKFISH NA POSIÇÃO ATUAL" in prompt
    assert "+0.35" in prompt
    assert "e5 (e7e5)" in prompt
    assert "c5 (+0.20)" in prompt
    assert "não diga que a avaliação do motor está indisponível" in prompt


def test_prompt_do_chat_sem_snapshot_nao_promete_motor() -> None:
    import main

    prompt = main.build_trainer_prompt(_chat_request())
    assert "AVALIAÇÃO DO STOCKFISH NA POSIÇÃO ATUAL" not in prompt
    assert "nunca diga que não os recebeu" in prompt
    assert "Só diga que não há avaliação do Stockfish" in prompt


# --- conversa do agente por partida ---------------------------------------


def test_conversa_do_agente_fica_ligada_a_partida(tmp_path) -> None:
    from storage import Storage

    storage = Storage(tmp_path / "conv.db")
    game = storage.create_game()
    other = storage.create_game()

    assert storage.get_chat_conversation(game["id"]) is None
    storage.set_chat_conversation(game["id"], "conv-1")
    assert storage.get_chat_conversation(game["id"]) == "conv-1"
    assert storage.get_chat_conversation(other["id"]) is None

    storage.set_chat_conversation(game["id"], "conv-2")
    assert storage.get_chat_conversation(game["id"]) == "conv-2"

    storage.clear_chat_conversation(game["id"])
    assert storage.get_chat_conversation(game["id"]) is None


def test_exclusao_da_partida_apaga_a_conversa(tmp_path) -> None:
    import sqlite3

    from storage import Storage

    storage = Storage(tmp_path / "conv-cascade.db")
    game = storage.create_game()
    storage.set_chat_conversation(game["id"], "conv-x")

    conn = sqlite3.connect(storage.path)
    try:
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("DELETE FROM games WHERE id = ?", (game["id"],))
        conn.commit()
        count = conn.execute(
            "SELECT COUNT(*) FROM chat_conversations WHERE game_id = ?",
            (game["id"],),
        ).fetchone()[0]
    finally:
        conn.close()
    assert count == 0


def test_agy_retoma_conversa_salva() -> None:
    import main

    args = main._agy_args("/usr/bin/agy", "conv-123")
    assert "--conversation" in args
    assert args[args.index("--conversation") + 1] == "conv-123"

    sem = main._agy_args("/usr/bin/agy")
    assert "--conversation" not in sem


def test_poda_mantem_conversas_das_partidas_recentes(tmp_path) -> None:
    from storage import Storage

    storage = Storage(tmp_path / "poda.db")
    games = [storage.create_game()["id"] for _ in range(22)]
    for index, game_id in enumerate(games):
        storage.set_chat_conversation(game_id, f"conv-{index}")

    removed = storage.prune_chat_conversations(keep=20)

    assert sorted(removed) == ["conv-0", "conv-1"]
    assert storage.get_chat_conversation(games[0]) is None
    assert storage.get_chat_conversation(games[1]) is None
    assert storage.get_chat_conversation(games[2]) == "conv-2"
    assert storage.get_chat_conversation(games[-1]) == "conv-21"
