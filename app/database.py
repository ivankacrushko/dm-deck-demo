"""SQLite persistence for the D&D Initiative & HP Combat Tracker.

New in this version
-------------------
* `is_player`  — flag: True = PC (player character), False = monster/NPC.
* `is_hidden`  — flag: True = invisible to Player View.
* `exhaustion_level` — Wyczerpanie 0-6.
* `hp_description` helper — descriptive health labels for Player View.
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

from app.conditions import ALLOWED_STATUSES, CONDITIONS, EXHAUSTION_META


def hp_description(hp: int, max_hp: int) -> str:
    """Convert numeric HP to a descriptive health label for Player View."""
    if max_hp <= 0 or hp <= 0:
        return "Pokonany"
    pct = hp / max_hp
    if pct > 0.75:
        return "Nienaruszony"
    if pct > 0.50:
        return "Draśnięty"
    if pct > 0.25:
        return "Ranny"
    return "Ledwo żywy"


class CombatDatabase:
    """Thread-safe helper around SQLite."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        is_new_db = not self.db_path.exists()
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS combat_participants (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    initiative INTEGER NOT NULL,
                    hp INTEGER NOT NULL,
                    max_hp INTEGER NOT NULL,
                    statuses TEXT NOT NULL DEFAULT '[]',
                    exhaustion_level INTEGER NOT NULL DEFAULT 0,
                    is_player INTEGER NOT NULL DEFAULT 0,
                    is_hidden INTEGER NOT NULL DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            # Incremental migrations for existing databases
            existing = {
                r["name"]
                for r in conn.execute(
                    "PRAGMA table_info(combat_participants)"
                ).fetchall()
            }
            for col, definition in [
                ("exhaustion_level", "INTEGER NOT NULL DEFAULT 0"),
                ("is_player", "INTEGER NOT NULL DEFAULT 0"),
                ("is_hidden", "INTEGER NOT NULL DEFAULT 0"),
            ]:
                if col not in existing:
                    conn.execute(
                        f"ALTER TABLE combat_participants ADD COLUMN {col} {definition}"
                    )

            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS combat_state (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    current_participant_id INTEGER,
                    round_number INTEGER NOT NULL DEFAULT 1
                )
                """
            )
            conn.execute(
                "INSERT OR IGNORE INTO combat_state (id, current_participant_id, round_number)"
                " VALUES (1, NULL, 1)"
            )
            conn.commit()

        if is_new_db:
            self.seed_sample_combat()

    def seed_sample_combat(self) -> dict[str, Any]:
        with self._connect() as conn:
            count = conn.execute(
                "SELECT COUNT(*) FROM combat_participants"
            ).fetchone()[0]
            if count == 0:
                samples = [
                    # (name, initiative, hp, max_hp, statuses, exhaustion, is_player, is_hidden)
                    ("Kaelen (Paladyn)", 18, 42, 42, [], 0, 1, 0),
                    ("Lyra (Czarodziejka)", 15, 24, 28, ["Koncentracja"], 1, 1, 0),
                    ("Goblin Łucznik", 12, 11, 14, ["Przerażony"], 0, 0, 0),
                    ("Władca Cieni", 20, 85, 95, [], 0, 0, 1),  # hidden boss
                ]
                for s in samples:
                    conn.execute(
                        "INSERT INTO combat_participants "
                        "(name, initiative, hp, max_hp, statuses, exhaustion_level, is_player, is_hidden) "
                        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                        (s[0], s[1], s[2], s[3], json.dumps(s[4]), s[5], s[6], s[7]),
                    )
                first = conn.execute(
                    "SELECT id FROM combat_participants ORDER BY initiative DESC, id ASC LIMIT 1"
                ).fetchone()
                conn.execute(
                    "UPDATE combat_state SET current_participant_id = ?, round_number = 1 WHERE id = 1",
                    (first["id"] if first else None,),
                )
                conn.commit()
        return self.get_combat_state(role="dm")

    # ------------------------------------------------------------------ helpers

    def _row_to_dict(self, row: sqlite3.Row) -> dict[str, Any]:
        return {
            "id": row["id"],
            "name": row["name"],
            "initiative": row["initiative"],
            "hp": row["hp"],
            "max_hp": row["max_hp"],
            "statuses": json.loads(row["statuses"] or "[]"),
            "exhaustion_level": int(row["exhaustion_level"] or 0),
            "is_player": bool(row["is_player"]),
            "is_hidden": bool(row["is_hidden"]),
            "hp_description": hp_description(row["hp"], row["max_hp"]),
        }

    def _sorted_participants(self, conn: sqlite3.Connection) -> list[dict[str, Any]]:
        rows = conn.execute(
            "SELECT * FROM combat_participants ORDER BY initiative DESC, id ASC"
        ).fetchall()
        return [self._row_to_dict(r) for r in rows]

    def _fix_current(
        self,
        conn: sqlite3.Connection,
        participants: list[dict[str, Any]],
        current_id: int | None,
        round_number: int,
    ) -> tuple[int | None, int]:
        ids = [p["id"] for p in participants]
        if participants and current_id not in ids:
            current_id = ids[0]
            conn.execute(
                "UPDATE combat_state SET current_participant_id = ? WHERE id = 1",
                (current_id,),
            )
            conn.commit()
        elif not participants:
            current_id = None
            round_number = 1
            conn.execute(
                "UPDATE combat_state SET current_participant_id = NULL, round_number = 1 WHERE id = 1"
            )
            conn.commit()
        return current_id, round_number

    # ------------------------------------------------------------------ queries

    def get_combat_state(self, role: str = "dm") -> dict[str, Any]:
        with self._connect() as conn:
            all_participants = self._sorted_participants(conn)
            state_row = conn.execute(
                "SELECT current_participant_id, round_number FROM combat_state WHERE id = 1"
            ).fetchone()
            current_id = state_row["current_participant_id"] if state_row else None
            round_number = state_row["round_number"] if state_row else 1

            current_id, round_number = self._fix_current(
                conn, all_participants, current_id, round_number
            )

        # Role-based filtering
        if role == "player":
            visible = []
            for p in all_participants:
                if p["is_hidden"]:
                    # Hidden enemies are completely invisible to players
                    continue
                entry = {k: v for k, v in p.items()}
                if not p["is_player"]:
                    # Monsters: replace numeric HP with descriptive label
                    entry["hp"] = None
                    entry["max_hp"] = None
                    entry["hp_description"] = p["hp_description"]
                visible.append(entry)
            participants_out = visible
        else:
            participants_out = all_participants

        return {
            "participants": participants_out,
            "current_participant_id": current_id,
            "round_number": round_number,
            "allowed_statuses": list(ALLOWED_STATUSES),
            "conditions": CONDITIONS,
            "exhaustion_meta": EXHAUSTION_META,
        }

    # ------------------------------------------------------------------ writes

    def add_participant(
        self,
        name: str,
        initiative: int,
        max_hp: int,
        is_player: bool = False,
        is_hidden: bool = False,
    ) -> dict[str, Any]:
        clean_name = name.strip()
        if not clean_name:
            raise ValueError("Nazwa uczestnika nie może być pusta.")
        clamped_max_hp = max(1, int(max_hp))
        with self._connect() as conn:
            cur = conn.execute(
                "INSERT INTO combat_participants "
                "(name, initiative, hp, max_hp, statuses, exhaustion_level, is_player, is_hidden) "
                "VALUES (?, ?, ?, ?, '[]', 0, ?, ?)",
                (clean_name, int(initiative), clamped_max_hp, clamped_max_hp,
                 int(is_player), int(is_hidden)),
            )
            new_id = cur.lastrowid
            state_row = conn.execute(
                "SELECT current_participant_id FROM combat_state WHERE id = 1"
            ).fetchone()
            if state_row and state_row["current_participant_id"] is None:
                conn.execute(
                    "UPDATE combat_state SET current_participant_id = ?, round_number = 1 WHERE id = 1",
                    (new_id,),
                )
            conn.commit()
        return self.get_combat_state(role="dm")

    def update_hp(self, participant_id: int, delta: int) -> dict[str, Any]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT hp, max_hp FROM combat_participants WHERE id = ?",
                (participant_id,),
            ).fetchone()
            if row is None:
                raise KeyError(f"Participant {participant_id} not found")
            new_hp = max(0, min(row["max_hp"], row["hp"] + int(delta)))
            conn.execute(
                "UPDATE combat_participants SET hp = ? WHERE id = ?",
                (new_hp, participant_id),
            )
            conn.commit()
        return self.get_combat_state(role="dm")

    def toggle_status(self, participant_id: int, status: str) -> dict[str, Any]:
        if status not in ALLOWED_STATUSES:
            raise ValueError(f"Unsupported status: {status}")
        with self._connect() as conn:
            row = conn.execute(
                "SELECT statuses FROM combat_participants WHERE id = ?",
                (participant_id,),
            ).fetchone()
            if row is None:
                raise KeyError(f"Participant {participant_id} not found")
            statuses: list[str] = json.loads(row["statuses"] or "[]")
            if status in statuses:
                statuses.remove(status)
            else:
                statuses.append(status)
            conn.execute(
                "UPDATE combat_participants SET statuses = ? WHERE id = ?",
                (json.dumps(statuses), participant_id),
            )
            conn.commit()
        return self.get_combat_state(role="dm")

    def set_exhaustion(self, participant_id: int, level: int) -> dict[str, Any]:
        clamped = max(0, min(6, int(level)))
        with self._connect() as conn:
            if conn.execute(
                "SELECT id FROM combat_participants WHERE id = ?", (participant_id,)
            ).fetchone() is None:
                raise KeyError(f"Participant {participant_id} not found")
            conn.execute(
                "UPDATE combat_participants SET exhaustion_level = ? WHERE id = ?",
                (clamped, participant_id),
            )
            conn.commit()
        return self.get_combat_state(role="dm")

    def set_flags(
        self,
        participant_id: int,
        is_player: bool | None = None,
        is_hidden: bool | None = None,
    ) -> dict[str, Any]:
        """Toggle is_player or is_hidden flags on a participant."""
        updates: list[str] = []
        params: list[Any] = []
        if is_player is not None:
            updates.append("is_player = ?")
            params.append(int(is_player))
        if is_hidden is not None:
            updates.append("is_hidden = ?")
            params.append(int(is_hidden))
        if not updates:
            return self.get_combat_state(role="dm")
        params.append(participant_id)
        with self._connect() as conn:
            if conn.execute(
                "SELECT id FROM combat_participants WHERE id = ?", (participant_id,)
            ).fetchone() is None:
                raise KeyError(f"Participant {participant_id} not found")
            conn.execute(
                f"UPDATE combat_participants SET {', '.join(updates)} WHERE id = ?",
                params,
            )
            conn.commit()
        return self.get_combat_state(role="dm")

    def next_turn(self) -> dict[str, Any]:
        with self._connect() as conn:
            participants = self._sorted_participants(conn)
            if not participants:
                return self.get_combat_state(role="dm")
            state_row = conn.execute(
                "SELECT current_participant_id, round_number FROM combat_state WHERE id = 1"
            ).fetchone()
            current_id = state_row["current_participant_id"]
            round_number = state_row["round_number"]
            ids = [p["id"] for p in participants]

            if current_id not in ids:
                next_id = ids[0]
            else:
                idx = ids.index(current_id)
                if idx + 1 < len(ids):
                    next_id = ids[idx + 1]
                else:
                    next_id = ids[0]
                    round_number += 1

            conn.execute(
                "UPDATE combat_state SET current_participant_id = ?, round_number = ? WHERE id = 1",
                (next_id, round_number),
            )
            conn.commit()
        return self.get_combat_state(role="dm")

    def remove_participant(self, participant_id: int) -> dict[str, Any]:
        with self._connect() as conn:
            participants = self._sorted_participants(conn)
            ids = [p["id"] for p in participants]
            state_row = conn.execute(
                "SELECT current_participant_id, round_number FROM combat_state WHERE id = 1"
            ).fetchone()
            current_id = state_row["current_participant_id"]
            round_number = state_row["round_number"]

            next_id = current_id
            if current_id == participant_id and len(ids) > 1:
                idx = ids.index(participant_id)
                next_id = ids[idx + 1] if idx + 1 < len(ids) else ids[0]
            elif len(ids) <= 1:
                next_id = None
                round_number = 1

            conn.execute(
                "DELETE FROM combat_participants WHERE id = ?", (participant_id,)
            )
            conn.execute(
                "UPDATE combat_state SET current_participant_id = ?, round_number = ? WHERE id = 1",
                (next_id, round_number),
            )
            conn.commit()
        return self.get_combat_state(role="dm")

    def clear_combat(self) -> dict[str, Any]:
        with self._connect() as conn:
            conn.execute("DELETE FROM combat_participants")
            conn.execute(
                "UPDATE combat_state SET current_participant_id = NULL, round_number = 1 WHERE id = 1"
            )
            conn.commit()
        return self.get_combat_state(role="dm")
