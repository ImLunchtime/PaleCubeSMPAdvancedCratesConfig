from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path


BASE_DIR = Path(r"c:\Users\Knox\Desktop\CBLF\TestServer\plugins\AdvancedCrates")
SOURCE_PATH = BASE_DIR / "卡池_武器.txt"
OUTPUT_PATH = BASE_DIR / "Crates" / "苍白立方_武器.yml"

ROMAN_TO_INT = {
    "I": 1,
    "II": 2,
    "III": 3,
    "IV": 4,
    "V": 5,
}

MATERIAL_MAP = {
    "钻石剑": "diamond_sword",
    "下界合金剑": "netherite_sword",
    "钻石长矛": "diamond_spear",
    "下界合金长矛": "netherite_spear",
    "钻石斧": "diamond_axe",
    "下界合金斧": "netherite_axe",
    "弓": "bow",
    "弩": "crossbow",
    "重锤": "mace",
    "三叉戟": "trident",
}

ENCHANT_MAP = {
    "锋利": "sharpness",
    "耐久": "unbreaking",
    "火焰附加": "fire_aspect",
    "亡灵杀手": "smite",
    "节肢杀手": "bane_of_arthropods",
    "横扫之刃": "sweeping_edge",
    "抢夺": "looting",
    "经验修补": "mending",
    "力量": "power",
    "冲击": "punch",
    "火矢": "flame",
    "无限": "infinity",
    "穿透": "piercing",
    "快速装填": "quick_charge",
    "多重射击": "multishot",
    "致密": "density",
    "破甲": "breach",
    # 卡池文本写成“风暴”，本服语言文件中的正式名是“风爆”。
    "风暴": "wind_burst",
    "风爆": "wind_burst",
    # Spear 的专属附魔在当前物品体系里使用 lunge。
    "突刺": "lunge",
    "穿刺": "impaling",
    "忠诚": "loyalty",
    "引雷": "channeling",
    "激流": "riptide",
}


@dataclass
class RewardEntry:
    key: str
    material: str
    display_name: str
    preview_name: str
    command: str
    chance: str


def yaml_quote(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def parse_roman_level(token: str) -> tuple[str, int]:
    match = re.fullmatch(r"(.+?)(I|II|III|IV|V)", token)
    if not match:
        raise ValueError(f"无法解析附魔等级: {token}")
    base_name, roman = match.groups()
    return base_name, ROMAN_TO_INT[roman]


def parse_pool_text(source_text: str) -> tuple[int, list[RewardEntry]]:
    crate_size_match = re.search(r"抽数（Crate Size）：\s*(\d+)", source_text)
    if not crate_size_match:
        raise ValueError("未找到抽数（Crate Size）配置")
    crate_size = int(crate_size_match.group(1))

    rewards: list[RewardEntry] = []
    reward_index = 0
    seen_keys: set[str] = set()

    for raw_line in source_text.splitlines():
        line = raw_line.strip()
        if not line or line == "武器" or line.startswith("抽数（Crate Size）"):
            continue
        if "——" not in line:
            continue

        left, right = line.split("——", 1)
        chance_match = re.search(r"(\d+(?:\.\d+)?)\s*%", right)
        if not chance_match:
            raise ValueError(f"无法解析概率: {line}")
        chance = chance_match.group(1)

        parts = [part.strip() for part in left.split("｜")]
        parts = [part for part in parts if part]
        if len(parts) < 2:
            raise ValueError(f"奖励格式不完整: {line}")

        material_cn = parts[0]
        if material_cn not in MATERIAL_MAP:
            raise ValueError(f"未知物品名: {material_cn}")
        material_id = MATERIAL_MAP[material_cn]

        enchant_pairs: list[tuple[str, int, str]] = []
        for enchant_token in parts[1:]:
            enchant_cn, level = parse_roman_level(enchant_token)
            enchant_id = ENCHANT_MAP.get(enchant_cn)
            if enchant_id is None:
                raise ValueError(f"未知附魔名: {enchant_cn}")
            enchant_pairs.append((enchant_id, level, enchant_token))

        reward_index += 1
        reward_key = f"reward_{reward_index:03d}"
        if reward_key in seen_keys:
            raise ValueError(f"奖励键重复: {reward_key}")
        seen_keys.add(reward_key)

        enchantments_expr = ",".join(f"{enchant_id}:{level}" for enchant_id, level, _ in enchant_pairs)
        display_suffix = "｜".join(token for _, _, token in enchant_pairs)
        display_name = f"&e{material_cn} &7[{display_suffix}]"
        preview_name = f"&e{material_cn} &f({display_suffix})"
        command = f"minecraft:give {{player_name}} minecraft:{material_id}[enchantments={{{enchantments_expr}}}]"

        rewards.append(
            RewardEntry(
                key=reward_key,
                material=material_id.upper(),
                display_name=display_name,
                preview_name=preview_name,
                command=command,
                chance=chance,
            )
        )

    if not rewards:
        raise ValueError("未解析到任何奖励")
    return crate_size, rewards


def build_output(crate_size: int, rewards: list[RewardEntry]) -> str:
    final_message_lines = [
        "FinalMessage:",
        f"  - {yaml_quote('&b&l苍白立方武器编译&f: &a{player_name} &f抽中了 &b&l武器箱奖励')}",
        "  - '&5&l本次奖励'",
    ]
    final_opener_lines = [
        "FinalMessageToOpener:",
        f"  - {yaml_quote('&b&l苍白立方武器编译&f: &a{player_name} &f抽中了 &b&l武器箱奖励')}",
        "  - '&5&l本次奖励'",
    ]
    for index in range(1, crate_size + 1):
        reward_line = yaml_quote(f"&d{index}: &f{{ColoredReward:{index}}}")
        final_message_lines.append(f"  - {reward_line}")
        final_opener_lines.append(f"  - {reward_line}")
    final_message_lines.extend(
        [
            "  - '&7'",
            "  - '&3输入&c/crateshop&3获取你自己的架构模块，开始抽卡！'",
        ]
    )
    final_opener_lines.extend(
        [
            "  - '&7'",
            "  - '&3输入&c/crateshop&3获取你自己的架构模块，开始抽卡！'",
        ]
    )

    lines = [
        "Animation: Knight",
        "Proximity_Distance: 8",
        "AnimationVisibilityOption: Proximity",
        "Material: ENDER_CHEST",
        "OnlyPlaceable: true",
        "RewardsDontRepeat: true",
        "Enchanted: false",
        f"Name: {yaml_quote('&b&l编译器&7-&6武器')}",
        "RewardHologram:",
        f"  - {yaml_quote('&c你不应该看到这个...哈哈')}",
        f"Size: {crate_size}",
        "Lores:",
        "  - ' '",
        "KeyCrate:",
        "  Require: true",
        "  Material: TRIPWIRE_HOOK",
        "  MatchName: true",
        "  MatchLore: true",
        "  MatchEnchants: false",
        "  MatchNBT: false",
        f"  Name: {yaml_quote('&b&l架构模块&7-&6武器')}",
        "  Enchanted: true",
        "  Lores:",
        "    - ' '",
        f"    - {yaml_quote('&7拿着它对着相应的编译器右键激活编译器。')}",
        f"    - {yaml_quote('&7输入&9/warp crates&7传送到抽卡处。')}",
        "    - ' '",
        f"    - {yaml_quote('&6⭐ &f苍白立方')}",
        "  Damage: 0",
        "  Glow: true",
        "  Amount: 1",
        "  ItemFlags:",
        "    - HIDE_ENCHANTS",
        "ClosedCrateText:",
        f"  - {yaml_quote('&b&l编译器&7-&6武器')}",
        f"  - {yaml_quote('&7(&b左键&f预览奖励内容&7)')}",
        f"  - {yaml_quote('&7(&b右键&f开始&d编译武器&7)')}",
        *final_message_lines,
        *final_opener_lines,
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

    for reward in rewards:
        lines.extend(
            [
                f"  '{reward.key}':",
                f"    Material: {reward.material}",
                "    Glow: true",
                f"    Name: {yaml_quote(reward.display_name)}",
                "    GiveConfiguratedItem: false",
                f"    PreviewName: {yaml_quote(reward.preview_name)}",
                "    PreviewLores:",
                "      - '&7一把武器'",
                "      - ''",
                f"      - {yaml_quote(f'&7概率： {reward.chance}%')}",
                "    Commands:",
                f"      - {yaml_quote(reward.command)}",
                f"    Chance: {reward.chance}",
                "    Amount: 1",
                "    ItemFlags: []",
                "    LinkedRewards: []",
                "    Damage: 0",
            ]
        )

    lines.extend(
        [
            "Glow: false",
            "Amount: 1",
            "MessagesToPlayer: []",
            "PrizeSize: 0",
            "CommandOnCratePlace: []",
            "Damage: 0",
            "NBTtags: ''",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> None:
    source_text = SOURCE_PATH.read_text(encoding="utf-8")
    crate_size, rewards = parse_pool_text(source_text)
    output_text = build_output(crate_size, rewards)
    OUTPUT_PATH.write_text(output_text, encoding="utf-8", newline="\n")
    print(f"已生成 {OUTPUT_PATH}，共 {len(rewards)} 个奖励，Size={crate_size}")


if __name__ == "__main__":
    main()
