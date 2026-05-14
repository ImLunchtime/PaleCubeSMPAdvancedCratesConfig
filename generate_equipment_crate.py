from __future__ import annotations

import re
from pathlib import Path


BASE_DIR = Path(r"c:\Users\Knox\Desktop\CBLF\TestServer\plugins\AdvancedCrates")
POOL_FILE = BASE_DIR / "卡池_装备.txt"
OUTPUT_FILE = BASE_DIR / "Crates" / "苍白立方_装备.yml"

ITEMS = {
    "钻石头盔": ("DIAMOND_HELMET", "minecraft:diamond_helmet"),
    "下界合金头盔": ("NETHERITE_HELMET", "minecraft:netherite_helmet"),
    "钻石胸甲": ("DIAMOND_CHESTPLATE", "minecraft:diamond_chestplate"),
    "下界合金胸甲": ("NETHERITE_CHESTPLATE", "minecraft:netherite_chestplate"),
    "钻石护腿": ("DIAMOND_LEGGINGS", "minecraft:diamond_leggings"),
    "下界合金护腿": ("NETHERITE_LEGGINGS", "minecraft:netherite_leggings"),
    "钻石靴子": ("DIAMOND_BOOTS", "minecraft:diamond_boots"),
    "下界合金靴子": ("NETHERITE_BOOTS", "minecraft:netherite_boots"),
}

ENCHANTMENTS = {
    "火焰保护": "fire_protection",
    "弹射物保护": "projectile_protection",
    "爆炸保护": "blast_protection",
    "保护": "protection",
    "耐久": "unbreaking",
    "水下呼吸": "respiration",
    "水下速掘": "aqua_affinity",
    "经验修补": "mending",
    "荆棘": "thorns",
    "迅捷潜行": "swift_sneak",
    "冰霜行者": "frost_walker",
    "灵魂疾走": "soul_speed",
    "摔落缓冲": "feather_falling",
    "深海探索者": "depth_strider",
}

ROMAN_TO_INT = {
    "I": 1,
    "II": 2,
    "III": 3,
    "IV": 4,
    "V": 5,
}

ITEM_ALLOWED_ENCHANTMENTS = {
    "minecraft:diamond_helmet": {
        "fire_protection",
        "projectile_protection",
        "blast_protection",
        "protection",
        "unbreaking",
        "respiration",
        "aqua_affinity",
        "mending",
    },
    "minecraft:netherite_helmet": {
        "fire_protection",
        "projectile_protection",
        "blast_protection",
        "protection",
        "unbreaking",
        "respiration",
        "aqua_affinity",
        "mending",
    },
    "minecraft:diamond_chestplate": {
        "fire_protection",
        "projectile_protection",
        "blast_protection",
        "protection",
        "unbreaking",
        "thorns",
        "mending",
    },
    "minecraft:netherite_chestplate": {
        "fire_protection",
        "projectile_protection",
        "blast_protection",
        "protection",
        "unbreaking",
        "thorns",
        "mending",
    },
    "minecraft:diamond_leggings": {
        "fire_protection",
        "projectile_protection",
        "blast_protection",
        "protection",
        "unbreaking",
        "swift_sneak",
        "thorns",
        "mending",
    },
    "minecraft:netherite_leggings": {
        "fire_protection",
        "projectile_protection",
        "blast_protection",
        "protection",
        "unbreaking",
        "swift_sneak",
        "thorns",
        "mending",
    },
    "minecraft:diamond_boots": {
        "fire_protection",
        "projectile_protection",
        "blast_protection",
        "protection",
        "unbreaking",
        "frost_walker",
        "soul_speed",
        "feather_falling",
        "depth_strider",
        "mending",
    },
    "minecraft:netherite_boots": {
        "fire_protection",
        "projectile_protection",
        "blast_protection",
        "protection",
        "unbreaking",
        "frost_walker",
        "soul_speed",
        "feather_falling",
        "depth_strider",
        "mending",
    },
}


def parse_line(raw_line: str) -> dict[str, object] | None:
    line = raw_line.strip()
    if not line or "——" not in line:
        return None

    left, chance = [part.strip() for part in line.split("——", 1)]
    chance = chance.removesuffix("%").strip()
    segments = [segment.strip() for segment in left.split("｜") if segment.strip()]
    if not segments:
        return None

    item_name = segments[0]
    if item_name not in ITEMS:
        raise ValueError(f"未知装备名: {item_name}")

    material, item_id = ITEMS[item_name]
    enchant_pairs: list[tuple[str, int, str]] = []
    for enchant_text in segments[1:]:
        match = re.fullmatch(r"(.+?)(I|II|III|IV|V)$", enchant_text)
        if not match:
            raise ValueError(f"无法解析附魔等级: {enchant_text}")
        enchant_name, roman = match.groups()
        if enchant_name not in ENCHANTMENTS:
            raise ValueError(f"未知附魔名: {enchant_name}")
        enchant_id = ENCHANTMENTS[enchant_name]
        enchant_level = ROMAN_TO_INT[roman]
        enchant_pairs.append((enchant_name, enchant_level, enchant_id))

    validate_entry(item_name, item_id, enchant_pairs)

    enchant_command = ",".join(
        f"{enchant_id}:{level}" for _, level, enchant_id in enchant_pairs
    )
    enchant_name_text = "｜".join(
        f"{name}{int_to_roman(level)}" for name, level, _ in enchant_pairs
    )

    return {
        "material": material,
        "item_id": item_id,
        "item_name": item_name,
        "enchant_display": enchant_name_text,
        "enchant_command": enchant_command,
        "chance": chance,
    }


def validate_entry(
    item_name: str, item_id: str, enchant_pairs: list[tuple[str, int, str]]
) -> None:
    allowed = ITEM_ALLOWED_ENCHANTMENTS[item_id]
    protection_family = {
        "protection",
        "fire_protection",
        "projectile_protection",
        "blast_protection",
    }

    seen_ids: set[str] = set()
    seen_protection = 0
    for _, level, enchant_id in enchant_pairs:
        if enchant_id not in allowed:
            raise ValueError(f"{item_name} 不支持附魔 {enchant_id}")
        if enchant_id in seen_ids:
            raise ValueError(f"{item_name} 存在重复附魔 {enchant_id}")
        seen_ids.add(enchant_id)
        if enchant_id in protection_family:
            seen_protection += 1
        if enchant_id == "mending" and level != 1:
            raise ValueError(f"{item_name} 的经验修补等级异常: {level}")
    if seen_protection > 1:
        raise ValueError(f"{item_name} 同时含有多个保护系附魔")


def int_to_roman(value: int) -> str:
    for roman, number in ROMAN_TO_INT.items():
        if value == number:
            return roman
    raise ValueError(f"不支持的罗马数字等级: {value}")


def build_file(entries: list[dict[str, object]]) -> str:
    lines = [
        "Animation: Knight",
        "Proximity_Distance: 8",
        "AnimationVisibilityOption: Proximity",
        "Material: ENDER_CHEST",
        "OnlyPlaceable: true",
        "RewardsDontRepeat: true",
        "Enchanted: false",
        "Name: '&b&l编译器&7-&6装备'",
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
        "  Name: '&b&l架构模块&7-&6装备'",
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
        "  - '&b&l编译器&7-&6装备'",
        "  - '&7(&b左键&f预览奖励内容&7)'",
        "  - '&7(&b右键&f开始&d编译装备&7)'",
        "FinalMessage:",
        "  - '&b&l苍白立方装备编译&f: &a{player_name} &f抽中了 &b&l装备箱奖励'",
        "  - '&5&l本次奖励'",
        "  - '&d1: &f{ColoredReward:1}'",
        "  - '&7'",
        "  - '&3输入&c/crateshop&3获取你自己的架构模块，开始抽卡！'",
        "FinalMessageToOpener:",
        "  - '&b&l苍白立方装备编译&f: &a{player_name} &f抽中了 &b&l装备箱奖励'",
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

    for index, entry in enumerate(entries, start=1):
        reward_id = f"reward_{index:03d}"
        lines.extend(
            [
                f"  '{reward_id}':",
                f"    Material: {entry['material']}",
                "    Glow: true",
                f"    Name: '&e{entry['item_name']} &7[{entry['enchant_display']}]'",
                "    GiveConfiguratedItem: false",
                f"    PreviewName: '&e{entry['item_name']} &f({entry['enchant_display']})'",
                "    PreviewLores:",
                "      - '&7一件装备'",
                "      - ''",
                f"      - '&7概率： {entry['chance']}%'",
                "    Commands:",
                f"      - 'minecraft:give {{player_name}} {entry['item_id']}[enchantments={{{entry['enchant_command']}}}]'",
                f"    Chance: {entry['chance']}",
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
        ]
    )
    return "\n".join(lines) + "\n"


def main() -> None:
    entries = []
    for raw_line in POOL_FILE.read_text(encoding="utf-8").splitlines():
        parsed = parse_line(raw_line)
        if parsed is not None:
            entries.append(parsed)

    if not entries:
        raise ValueError("未解析到任何奖励条目")

    OUTPUT_FILE.write_text(build_file(entries), encoding="utf-8", newline="\n")
    print(f"Generated {OUTPUT_FILE} with {len(entries)} prizes.")


if __name__ == "__main__":
    main()
