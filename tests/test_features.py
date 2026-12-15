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
