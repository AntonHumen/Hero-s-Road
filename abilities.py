from dataclasses import dataclass


@dataclass(frozen=True)
class Effect:
    target: str
    stat: str
    amount: int
    kind: str


class Ability:

    def attack_bonus(self, hero, enemy):
        return 0

    def on_hero_hit(self, hero, enemy):
        return []


class LowHpRage(Ability):

    def __init__(self, hp_threshold=5, bonus=2):
        self.hp_threshold = hp_threshold
        self.bonus = bonus

    def attack_bonus(self, hero, enemy):
        return self.bonus if hero.stats.hp <= self.hp_threshold else 0


class ArmorRage(Ability):

    def __init__(self, bonus=3):
        self.bonus = bonus

    def attack_bonus(self, hero, enemy):
        return self.bonus if hero.stats.shield > 0 else 0


class SpeedStrike(Ability):

    def __init__(self, bonus=2):
        self.bonus = bonus

    def attack_bonus(self, hero, enemy):
        return self.bonus if enemy.stats.speed > hero.stats.speed else 0


class Regeneration(Ability):

    def __init__(self, every=2, amount=1):
        self.every = every
        self.amount = amount
        self.hits = 0

    def on_hero_hit(self, hero, enemy):
        stats = enemy.stats
        if not stats.is_alive() or stats.hp >= stats.max_hp:
            return []
        self.hits += 1
        if self.hits % self.every == 0:
            healed = stats.heal(self.amount)
            if healed:
                return [Effect("enemy", "hp", healed, "heal")]
        return []


ABILITIES = {
    "low_hp_rage": LowHpRage,
    "armor_rage": ArmorRage,
    "speed_strike": SpeedStrike,
    "regeneration": Regeneration,
}


def create_ability(spec):
    if not spec:
        return Ability()
    params = dict(spec)
    kind = params.pop("type", None)
    if kind not in ABILITIES:
        raise ValueError(f"Невідома здібність: {kind!r}")
    return ABILITIES[kind](**params)
