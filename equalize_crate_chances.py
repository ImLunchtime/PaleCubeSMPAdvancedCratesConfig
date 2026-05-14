from __future__ import annotations

import re
from decimal import Decimal, ROUND_DOWN, getcontext
from pathlib import Path


getcontext().prec = 28

REWARD_START_RE = re.compile(r"^  'reward_\d+':\s*$")
CHANCE_RE = re.compile(r"^(\s*Chance:\s*)([0-9]+(?:\.[0-9]+)?)\s*$")
PREVIEW_PROB_RE = re.compile(r"^(\s*-\s+'&7概率：\s*)([0-9]+(?:\.[0-9]+)?)%(.*)$")


def format_decimal(value: Decimal) -> str:
    text = format(value.normalize(), "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text or "0"


def build_equal_shares(count: int, decimals: int = 6) -> list[Decimal]:
    if count <= 0:
        raise ValueError("count must be positive")

    total = Decimal("100")
    quantum = Decimal("1").scaleb(-decimals)
    base = (total / Decimal(count)).quantize(quantum, rounding=ROUND_DOWN)
    shares = [base for _ in range(count)]
    shares[-1] = total - sum(shares[:-1], Decimal("0"))
    return shares


def equalize_file(path: Path) -> tuple[int, list[Decimal]]:
    lines = path.read_text(encoding="utf-8").splitlines()
    reward_indices = [index for index, line in enumerate(lines) if REWARD_START_RE.match(line)]

    if not reward_indices:
        raise ValueError(f"No rewards found in {path}")

    shares = build_equal_shares(len(reward_indices))
    reward_index_map = {start: idx for idx, start in enumerate(reward_indices)}

    current_reward = None
    for line_index, line in enumerate(lines):
        if line_index in reward_index_map:
            current_reward = reward_index_map[line_index]
            continue

        if current_reward is None:
            continue

        chance_match = CHANCE_RE.match(line)
        if chance_match:
            lines[line_index] = f"{chance_match.group(1)}{format_decimal(shares[current_reward])}"
            continue

        preview_match = PREVIEW_PROB_RE.match(line)
        if preview_match:
            lines[line_index] = (
                f"{preview_match.group(1)}{format_decimal(shares[current_reward])}%{preview_match.group(3)}"
            )

    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return len(reward_indices), shares


def main() -> None:
    base_dir = Path(__file__).resolve().parent / "Crates"
    targets = [
        base_dir / "苍白立方_装备.yml",
        base_dir / "苍白立方_武器.yml",
    ]

    for target in targets:
        count, shares = equalize_file(target)
        print(
            f"{target.name}: {count} rewards, equal chance {format_decimal(shares[0])}, "
            f"last chance {format_decimal(shares[-1])}, total {format_decimal(sum(shares, Decimal('0')))}"
        )


if __name__ == "__main__":
    main()
