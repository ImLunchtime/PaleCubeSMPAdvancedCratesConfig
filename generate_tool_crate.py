from __future__ import annotations

import argparse
import re
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Iterable


ROOT = Path(__file__).resolve().parent
DEFAULT_INPUT = ROOT / "卡池_工具.txt"
DEFAULT_OUTPUT = ROOT / "Crates" / "苍白立方_工具.yml"


ROMAN_TO_INT = {
    "I": 1,
    "II": 2,
    "III": 3,
    "IV": 4,
    "V": 5,
    "VI": 6,
    "VII": 7,
    "VIII": 8,
    "IX": 9,
    "X": 10,
}


ITEM_DEFINITIONS = {
    "钻石镐": {
        "material": "DIAMOND_PICKAXE",
        "command_id": "minecraft:diamond_pickaxe",
        "category": "tool",
    },
    "下界合金镐": {
        "material": "NETHERITE_PICKAXE",
        "command_id": "minecraft:netherite_pickaxe",
        "category": "tool",
    },
    "钻石斧": {
        "material": "DIAMOND_AXE",
        "command_id": "minecraft:diamond_axe",
        "category": "tool",
    },
    "下界合金斧": {
        "material": "NETHERITE_AXE",
        "command_id": "minecraft:netherite_axe",
        "category": "tool",
    },
    "钻石铲": {
        "material": "DIAMOND_SHOVEL",
        "command_id": "minecraft:diamond_shovel",
        "category": "tool",
    },
    "下界合金铲": {
        "material": "NETHERITE_SHOVEL",
        "command_id": "minecraft:netherite_shovel",
        "category": "tool",
    },
    "钻石锄": {
        "material": "DIAMOND_HOE",
        "command_id": "minecraft:diamond_hoe",
        "category": "tool",
    },
    "下界合金锄": {
        "material": "NETHERITE_HOE",
        "command_id": "minecraft:netherite_hoe",
        "category": "tool",
    },
    "钓鱼竿": {
        "material": "FISHING_ROD",
        "command_id": "minecraft:fishing_rod",
        "category": "fishing_rod",
    },
}


ENCHANTMENT_DEFINITIONS = {
    "效率": {
        "id": "efficiency",
        "max_level": 5,
        "categories": {"tool"},
    },
    "耐久": {
        "id": "unbreaking",
        "max_level": 3,
        "categories": {"tool", "fishing_rod"},
    },
    "时运": {
        "id": "fortune",
        "max_level": 3,
        "categories": {"tool"},
    },
    "精准采集": {
        "id": "silk_touch",
        "max_level": 1,
        "categories": {"tool"},
    },
    "经验修补": {
        "id": "mending",
        "max_level": 1,
        "categories": {"tool", "fishing_rod"},
    },
    "饵钓": {
        "id": "lure",
        "max_level": 3,
        "categories": {"fishing_rod"},
    },
    "海之眷顾": {
        "id": "luck_of_the_sea",
        "max_level": 3,
        "categories": {"fishing_rod"},
    },
    "消失诅咒": {
        "id": "vanishing_curse",
        "max_level": 1,
        "categories": {"tool", "fishing_rod"},
    },
}


CONFLICT_GROUPS = [
    {"fortune", "silk_touch"},
]


ENTRY_PATTERN = re.compile(
    r"^(?P<left>.+?)\s*(?:——|--|—|－|-)\s*(?P<chance>\d+(?:\.\d+)?)\s*%?\s*$"
)
LEVEL_PATTERN = re.compile(r"^(?P<name>.+?)(?P<level>IX|IV|V?I{0,3}|[1-9]\d*)$")


@dataclass(frozen=True)
class ParsedEnchant:
    zh_name: str
    enchant_id: str
    level: int


@dataclass(frozen=True)
class Reward:
    item_name: str
    material: str
    command_id: str
    category: str
    enchants: list[ParsedEnchant]
    chance: Decimal
    chance_text: str


def normalize_line(raw_line: str) -> str:
    return raw_line.strip().replace("\ufeff", "")


def parse_level(level_text: str) -> int:
    if level_text.isdigit():
        return int(level_text)
    if level_text not in ROMAN_TO_INT:
        raise ValueError(f"无法识别附魔等级: {level_text}")
    return ROMAN_TO_INT[level_text]


def parse_enchant(token: str) -> ParsedEnchant:
    compact = re.sub(r"\s+", "", token)
    match = LEVEL_PATTERN.match(compact)
    if not match:
        raise ValueError(f"无法解析附魔片段: {token}")

    zh_name = match.group("name")
    level = parse_level(match.group("level"))
    definition = ENCHANTMENT_DEFINITIONS.get(zh_name)
    if definition is None:
        raise ValueError(f"未知附魔名称: {zh_name}")
    if level > definition["max_level"]:
        raise ValueError(f"附魔等级超过上限: {token}")

    return ParsedEnchant(
        zh_name=zh_name,
        enchant_id=definition["id"],
        level=level,
    )


def parse_reward_line(line: str) -> Reward:
    match = ENTRY_PATTERN.match(line)
    if not match:
        raise ValueError(f"无法解析奖励行: {line}")

    left = match.group("left").strip()
    chance_text = match.group("chance")
    chance = Decimal(chance_text)
    parts = [part.strip() for part in re.split(r"[|｜]", left) if part.strip()]
    if len(parts) < 2:
        raise ValueError(f"奖励行缺少附魔信息: {line}")

    item_name = parts[0]
    item_definition = ITEM_DEFINITIONS.get(item_name)
    if item_definition is None:
        raise ValueError(f"未知物品名称: {item_name}")

    enchants = [parse_enchant(token) for token in parts[1:]]
    reward = Reward(
        item_name=item_name,
        material=item_definition["material"],
        command_id=item_definition["command_id"],
        category=item_definition["category"],
        enchants=enchants,
        chance=chance,
        chance_text=chance_text,
    )
    validate_reward(reward)
    return reward


def validate_reward(reward: Reward) -> None:
    seen_ids: set[str] = set()
    for enchant in reward.enchants:
        if enchant.enchant_id in seen_ids:
            raise ValueError(f"{reward.item_name} 存在重复附魔: {enchant.zh_name}")
        seen_ids.add(enchant.enchant_id)

        definition = ENCHANTMENT_DEFINITIONS[enchant.zh_name]
        if reward.category not in definition["categories"]:
            raise ValueError(
                f"{reward.item_name} 不支持附魔 {enchant.zh_name}{to_roman(enchant.level)}"
            )

    enchant_ids = {enchant.enchant_id for enchant in reward.enchants}
    for conflict_group in CONFLICT_GROUPS:
        if len(conflict_group & enchant_ids) > 1:
            conflicts = sorted(conflict_group & enchant_ids)
            raise ValueError(f"{reward.item_name} 存在互斥附魔: {', '.join(conflicts)}")


def to_roman(level: int) -> str:
    for roman, value in ROMAN_TO_INT.items():
        if value == level:
            return roman
    return str(level)


def parse_rewards(text: str) -> list[Reward]:
    rewards: list[Reward] = []
    for raw_line in text.splitlines():
        line = normalize_line(raw_line)
        if not line or line == "工具":
            continue
        rewards.append(parse_reward_line(line))

    if not rewards:
        raise ValueError("未解析到任何奖励")

    total = sum((reward.chance for reward in rewards), Decimal("0"))
    if total != Decimal("100"):
        raise ValueError(f"总概率不是 100%，当前为 {total}%")

    return rewards


def yaml_quote(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def format_enchants_for_display(enchants: Iterable[ParsedEnchant], bracket: str) -> str:
    left, right = ("[", "]") if bracket == "square" else ("(", ")")
    body = "｜".join(f"{enchant.zh_name}{to_roman(enchant.level)}" for enchant in enchants)
    return f"{left}{body}{right}"


def format_enchants_for_command(enchants: Iterable[ParsedEnchant]) -> str:
    return ",".join(f"{enchant.enchant_id}:{enchant.level}" for enchant in enchants)


def build_reward_block(index: int, reward: Reward) -> list[str]:
    chance_text = reward.chance_text
    reward_id = f"reward_{index:03d}"
    display_square = format_enchants_for_display(reward.enchants, "square")
    display_round = format_enchants_for_display(reward.enchants, "round")
    command_enchants = format_enchants_for_command(reward.enchants)
    command = (
        f"minecraft:give {{player_name}} {reward.command_id}"
        f"[enchantments={{{command_enchants}}}]"
    )

    return [
        f"  {yaml_quote(reward_id)}:",
        f"    Material: {reward.material}",
        "    Glow: true",
        f"    Name: {yaml_quote(f'&e{reward.item_name} &7{display_square}')}",
        "    GiveConfiguratedItem: false",
        f"    PreviewName: {yaml_quote(f'&e{reward.item_name} &f{display_round}')}",
        "    PreviewLores:",
        "      - '&7一件工具'",
        "      - ''",
        f"      - {yaml_quote(f'&7概率： {chance_text}%')}",
        "    Commands:",
        f"      - {yaml_quote(command)}",
        f"    Chance: {chance_text}",
        "    Amount: 1",
        "    ItemFlags: []",
        "    LinkedRewards: []",
        "    Damage: 0",
    ]


def build_yaml(rewards: list[Reward]) -> str:
    lines = [
        "Animation: Knight",
        "Proximity_Distance: 8",
        "AnimationVisibilityOption: Proximity",
        "Material: ENDER_CHEST",
        "OnlyPlaceable: true",
        "RewardsDontRepeat: true",
        "Enchanted: false",
        "Name: '&b&l编译器&7-&6工具'",
        "RewardHologram:",
        "  - '&c你不应该看到这个...哈哈'",
        "Size: 1",
        "Lores:",
        "  - ' '",
        "KeyCrate:",
        "  Require: true",
        "  Material: TRIPWIRE_HOOK",
        "  MatchName: true",
        "  MatchLore: true",
        "  MatchEnchants: false",
        "  MatchNBT: false",
        "  Name: '&b&l架构模块&7-&6工具'",
        "  Enchanted: true",
        "  Lores:",
        "    - ' '",
        "    - '&7拿着它对着相应的编译器右键激活编译器。'",
        "    - '&7输入&9/warp crates&7传送到抽卡处。'",
        "    - ' '",
        "    - '&6⭐ &f苍白立方'",
        "  Damage: 0",
        "  Glow: true",
        "  Amount: 1",
        "  ItemFlags:",
        "    - HIDE_ENCHANTS",
        "ClosedCrateText:",
        "  - '&b&l编译器&7-&6工具'",
        "  - '&7(&b左键&f预览奖励内容&7)'",
        "  - '&7(&b右键&f开始&d编译工具&7)'",
        "FinalMessage:",
        "  - '&b&l苍白立方编译&f: &a{player_name}  &f单抽 &f了一个 &b&l编译器&7-&6工具'",
        "  - '&5&l本次奖励'",
        "  - '&d1: &f{ColoredReward:1}'",
        "  - '&7'",
        "  - '&3输入&c/crateshop&3获取你自己的架构模块，开始抽卡！'",
        "FinalMessageToOpener:",
        "  - '&b&l苍白立方编译&f: &a{player_name}  &f单抽 &f了一个 &b&l编译器&7-&6工具'",
        "  - '&5&l本次奖励'",
        "  - '&d1: &f{ColoredReward:1}'",
        "  - '&7'",
        "  - '&3输入&c/crateshop&3获取你自己的架构模块，开始抽卡！'",
        "ParticleAnimations:",
        "  '0':",
        "    type: ENCHANTMENT_TABLE",
        "    range-x: 1.0",
        "    range-y: 1.0",
        "    range-z: 1.0",
        "    center-x: 0.0",
        "    center-y: 0.0",
        "    center-z: 0.0",
        "    speed: 20.0",
        "    amount: 16",
        "    animation: CIRCLE",
        "Prizes:",
    ]

    for index, reward in enumerate(rewards, start=1):
        lines.extend(build_reward_block(index, reward))

    lines.extend(
        [
            "Glow: false",
            "Amount: 1",
            "MessagesToPlayer: []",
            "PrizeSize: 0",
            "CommandOnCratePlace: []",
            "Damage: 0",
            "NBTtags: ''",
        ]
    )
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description="根据工具卡池文本生成 AdvancedCrates 配置。")
    parser.add_argument("input", nargs="?", default=str(DEFAULT_INPUT), help="输入卡池文本路径")
    parser.add_argument("output", nargs="?", default=str(DEFAULT_OUTPUT), help="输出 yml 路径")
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)

    rewards = parse_rewards(input_path.read_text(encoding="utf-8"))
    output_path.write_text(build_yaml(rewards), encoding="utf-8", newline="\n")
    print(f"已生成 {output_path} ，共 {len(rewards)} 个奖励。")


if __name__ == "__main__":
    main()
