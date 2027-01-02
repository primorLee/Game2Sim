"""The rules of Potion Craft: Alchemist Simulator for one customer order brew.

Nothing here knows about a robot, a 3D mesh, or MuJoCo. Events and continuous stirring/pouring
increments go in; potion coordinates, bottle health, tier alignment, and game/benchmark scores come out.
"""

import math

from env.layout import BASE_HERB_VECTORS

# name: (number in the game, number here, unit, where it comes from)
NUMBERS = {
    "starting_health": (
        1.0,
        1.0,
        "share",
        "source: Potion Craft Wiki (Bones) and ReiaTheGeia/potioncraft-plotter-web src/game-settings.ts",
    ),
    "bone_damage_per_unit": (
        0.40,
        0.40,
        "health/map_unit",
        "source: ReiaTheGeia/potioncraft-plotter-web src/game-settings.ts DANGER_HEALTH_DECREASE_PER_UNIT = -0.4",
    ),
    "lethal_bone_distance": (
        2.50,
        2.50,
        "map_unit",
        "source: ReiaTheGeia/potioncraft-plotter-web src/game-settings.ts DANGER_LENGTH_LETHAL = 2.5",
    ),
    "unground_herb_scale": (
        1.0,
        1.0,
        "multiplier",
        "source: Potion Craft Wiki (Mortar and Pestle); uncrushed ingredient travels base 1.0x path",
    ),
    "full_grind_herb_scale": (
        2.0,
        2.0,
        "multiplier",
        "source: Steam Store app 1210320 and Potion Craft Wiki (Mortar and Pestle); full grind extends reach to 2.0x",
    ),
    "grind_strokes_needed": (
        None,
        2,
        "strokes",
        "own choice: two physical pestle plunges (>= 23 mm travel with herb in mortar) complete 100% grind",
    ),
    "stir_rad_per_leg": (
        None,
        0.75,
        "rad",
        "own choice: cumulative physical stirring-spoon angular sweep required to advance one queued ingredient",
    ),
    "pour_rate_per_s": (
        None,
        2.10,
        "map_unit/s",
        "own choice: radial water-dilution speed toward origin (0, 0) while brass water ewer pours over cauldron",
    ),
    "bellows_strokes_needed": (
        None,
        2,
        "strokes",
        "own choice: two physical bellows compressions (>= 23 mm travel) heat coals to 100% and infuse effect",
    ),
    "tier1_radius": (
        1.48,
        1.48,
        "map_unit",
        "source: ReiaTheGeia/potioncraft-plotter-web POTION_RADIUS = 0.74 (two 0.74 icons touch within 1.48 units)",
    ),
    "tier2_radius": (
        0.75,
        0.75,
        "map_unit",
        "own choice: intermediate overlap threshold for Tier II potion quality",
    ),
    "tier3_radius": (
        0.40,
        0.40,
        "map_unit",
        "own choice: near-center alignment threshold for Tier III strong potion",
    ),
    "tier1_gold_mult": (
        1.00,
        1.00,
        "multiplier",
        "source: Potion Craft Wiki (Potions); Tier I pays 1.0x base effect price",
    ),
    "tier2_gold_mult": (
        1.75,
        1.75,
        "multiplier",
        "source: Potion Craft Wiki (Potions); Tier II pays 1.75x base effect price",
    ),
    "tier3_gold_mult": (
        2.50,
        2.50,
        "multiplier",
        "source: Potion Craft Wiki (Potions); Tier III pays 2.5x base effect price",
    ),
    "healing_base_gold": (
        10.0,
        10.0,
        "gold",
        "source: Potion Craft Wiki (Effects); Healing base price is 10 gold (25 gold at Tier III)",
    ),
    "poison_base_gold": (
        12.5,
        12.5,
        "gold",
        "source: Potion Craft Wiki (Effects); Poisoning base price is 12.5 gold (31.25 gold at Tier III)",
    ),
    "frost_base_gold": (
        20.0,
        20.0,
        "gold",
        "source: Potion Craft Wiki (Effects); Frost base price is 20 gold (50 gold at Tier III)",
    ),
    "fire_base_gold": (
        24.5,
        24.5,
        "gold",
        "source: Potion Craft Wiki (Effects); Fire base price is 24.5 gold (61.25 gold at Tier III)",
    ),
    "time_limit": (
        None,
        150.0,
        "s",
        "own choice: added benchmark round deadline so an idle policy terminates cleanly",
    ),
}

# Rules that can be switched off for Check 2 or reviewer ablation tests.
RULES = {
    "bone_hazard_damage": "entering the skull bone hazard drains 0.40 bottle health per map unit and ruins the potion at 0 health",
    "strict_tier3_order": "the customer order requires a strong Tier III potion (tier 3) rather than accepting Tier I or Tier II",
}


class Game:
    """Pure-Python rule engine for one Potion Craft brewing round."""

    def __init__(self, off=(), recipe=None):
        unknown = set(off) - set(RULES)
        if unknown:
            raise ValueError(f"no such rule: {', '.join(sorted(unknown))}")
        self.off = set(off)
        self.number = {name: here for name, (_, here, _, _) in NUMBERS.items()}

        recipe = recipe or {}
        self.effect = recipe.get("effect", "Frost")
        self.base_gold = float(recipe.get("base_gold", self.number["frost_base_gold"]))
        self.primary_herb = recipe.get("primary_herb", "waterbloom")
        self.secondary_herb = recipe.get("secondary_herb", "windbloom")
        self.herb_vectors = dict(recipe.get("herb_vectors", BASE_HERB_VECTORS))
        self.target_xy = tuple(recipe.get("target_xy", (5.98, 2.94)))
        self.bone_xy = tuple(recipe.get("bone_xy", (2.95, 4.02)))
        self.bone_radius = float(recipe.get("bone_radius", 1.78))

        self.seconds = 0.0
        self.score = 0.0
        self.benchmark_score = 0.0
        self.over = False
        self.completed = False
        self.timed_out = False
        self.ruined = False

        self.health = float(self.number["starting_health"])
        self.potion_xy = (0.0, 0.0)
        self.mortar_herb = None
        self.herb_grind_strokes = {name: 0 for name in self.herb_vectors}
        self.added_herbs = set()
        self.path_queue = []  # list of [herb_name, dx_rem, dy_rem, total_len]
        self.legs_stirred = 0
        self.total_moved_units = 0.0
        self.coal_strokes = 0
        self.infused_tier = 0
        self.subgoals = set()
        self.events = []

    def grind_share(self, herb):
        need = max(1, int(self.number["grind_strokes_needed"]))
        return min(1.0, self.herb_grind_strokes.get(herb, 0) / need)

    def herb_scale(self, herb):
        low = self.number["unground_herb_scale"]
        high = self.number["full_grind_herb_scale"]
        return low + (high - low) * self.grind_share(herb)

    def dist_to_target(self):
        return math.dist(self.potion_xy, self.target_xy)

    def current_tier(self):
        d = self.dist_to_target()
        if d <= self.number["tier3_radius"]:
            return 3
        if d <= self.number["tier2_radius"]:
            return 2
        if d <= self.number["tier1_radius"]:
            return 1
        return 0

    @property
    def coal_heat(self):
        need = max(1, int(self.number["bellows_strokes_needed"]))
        return min(1.0, self.coal_strokes / need)

    def _award_subgoal(self, name, points):
        if name not in self.subgoals and not self.ruined:
            self.subgoals.add(name)
            self.benchmark_score = round(min(100.0, self.benchmark_score + points), 3)

    def tell(self, event, **facts):
        self.events.append(
            {
                "t": round(self.seconds, 3),
                "event": event,
                **facts,
                "potion_xy": [round(self.potion_xy[0], 3), round(self.potion_xy[1], 3)],
                "health": round(self.health, 3),
                "score": round(self.score, 4),
                "benchmark_score": round(self.benchmark_score, 3),
            }
        )

    def _advance_point(self, nx, ny):
        """Move potion bottle from self.potion_xy to (nx, ny) in fine sub-steps to integrate bone damage."""
        ox, oy = self.potion_xy
        seg_len = math.hypot(nx - ox, ny - oy)
        if seg_len <= 1e-9:
            return
        steps = max(1, int(math.ceil(seg_len / 0.02)))
        step_len = seg_len / steps
        for i in range(1, steps + 1):
            frac = i / steps
            px = ox + frac * (nx - ox)
            py = oy + frac * (ny - oy)
            self.potion_xy = (px, py)
            self.total_moved_units += step_len
            if math.hypot(px - self.bone_xy[0], py - self.bone_xy[1]) <= self.bone_radius:
                if "bone_hazard_damage" not in self.off:
                    self.health = max(0.0, self.health - self.number["bone_damage_per_unit"] * step_len)
                    if self.health <= 1e-6:
                        self.health = 0.0
                        self.ruined = True
                        self.over = True
                        self.score = 0.0
                        self.tell("potion_ruined_by_bones", reason="bottle health depleted inside skull bone hazard")
                        return

    def happen(self, event, **facts):
        if self.over:
            return

        if event == "placed_in_mortar":
            herb = facts["herb"]
            self.mortar_herb = herb
            self.tell(event, herb=herb)
            return

        if event == "removed_from_mortar":
            herb = facts["herb"]
            if self.mortar_herb == herb:
                self.mortar_herb = None
            self.tell(event, herb=herb)
            return

        if event == "pestle_stroke":
            herb = self.mortar_herb
            if herb is not None and herb not in self.added_herbs:
                self.herb_grind_strokes[herb] = self.herb_grind_strokes.get(herb, 0) + 1
                share = self.grind_share(herb)
                self.tell(event, herb=herb, grind_share=round(share, 2))
                if herb == self.primary_herb and share >= 1.0 - 1e-9 and "herb_ground" not in self.subgoals:
                    self._award_subgoal("herb_ground", 10.0)
                    self.tell("herb_fully_ground", herb=herb, scale=round(self.herb_scale(herb), 2))
            else:
                self.tell(event, herb="none", grind_share=0.0)
            return

        if event == "herb_added_to_cauldron":
            herb = facts["herb"]
            if herb in self.added_herbs:
                return
            self.added_herbs.add(herb)
            if self.mortar_herb == herb:
                self.mortar_herb = None
            scale = self.herb_scale(herb)
            bx, by = self.herb_vectors[herb]
            dx, dy = bx * scale, by * scale
            self.path_queue.append([herb, dx, dy, math.hypot(dx, dy)])
            if herb == self.primary_herb:
                pts = 10.0 if self.grind_share(herb) >= 1.0 - 1e-9 else 5.0
                self._award_subgoal("primary_herb_cauldron", pts)
            elif herb == self.secondary_herb:
                self._award_subgoal("secondary_herb_cauldron", 10.0)
            self.tell(event, herb=herb, scale=round(scale, 2), queued_dx=round(dx, 3), queued_dy=round(dy, 3))
            return

        if event == "stir_increment":
            d_rad = max(0.0, float(facts.get("d_rad", 0.0)))
            if d_rad <= 0.0 or not self.path_queue:
                return
            rad_need = self.number["stir_rad_per_leg"]
            rem_rad = d_rad
            while rem_rad > 1e-9 and self.path_queue and not self.over:
                herb, dx_rem, dy_rem, total_len = self.path_queue[0]
                rem_len = math.hypot(dx_rem, dy_rem)
                if rem_len <= 1e-6:
                    self.path_queue.pop(0)
                    continue
                units_per_rad = total_len / rad_need
                advance = min(rem_len, rem_rad * units_per_rad)
                used_rad = advance / max(1e-9, units_per_rad)
                rem_rad -= used_rad
                ratio = advance / rem_len
                step_x = dx_rem * ratio
                step_y = dy_rem * ratio
                self.path_queue[0][1] -= step_x
                self.path_queue[0][2] -= step_y
                self._advance_point(self.potion_xy[0] + step_x, self.potion_xy[1] + step_y)
                if self.over:
                    return
                if math.hypot(self.path_queue[0][1], self.path_queue[0][2]) <= 1e-5:
                    self.path_queue.pop(0)
                    self.legs_stirred += 1
                    if self.legs_stirred == 1:
                        self._award_subgoal("first_leg_stirred", 15.0)
                        self.tell("first_leg_stirred", herb=herb)
                    elif self.legs_stirred == 2:
                        self._award_subgoal("second_leg_stirred", 15.0)
                        self.tell("second_leg_stirred", herb=herb)
                    else:
                        self.tell("extra_leg_stirred", herb=herb)
            return

        if event == "water_pour_increment":
            dt = max(0.0, float(facts.get("dt", 0.0)))
            r = math.hypot(*self.potion_xy)
            if dt <= 0.0 or r <= 1e-6:
                return
            pull = min(r, dt * self.number["pour_rate_per_s"])
            new_r = r - pull
            nx = self.potion_xy[0] * (new_r / r)
            ny = self.potion_xy[1] * (new_r / r)
            self._advance_point(nx, ny)
            if self.over:
                return
            if self.current_tier() == 3 and "water_diluted_tier3" not in self.subgoals:
                self._award_subgoal("water_diluted_tier3", 20.0)
                self.tell("water_diluted_to_tier3", dist_to_target=round(self.dist_to_target(), 3))
            return

        if event == "bellows_stroke":
            if self.total_moved_units <= 0.05 and not self.added_herbs:
                self.ruined = True
                self.over = True
                self.score = 0.0
                self.tell("bellows_pumped_empty", reason="heated an empty unbrewed cauldron")
                return
            self.coal_strokes += 1
            self.tell(event, strokes=self.coal_strokes, coal_heat=round(self.coal_heat, 2))
            if self.coal_strokes >= int(self.number["bellows_strokes_needed"]):
                tier = self.current_tier()
                self.infused_tier = tier
                mult = {
                    0: 0.0,
                    1: self.number["tier1_gold_mult"],
                    2: self.number["tier2_gold_mult"],
                    3: self.number["tier3_gold_mult"],
                }[tier]
                self.score = round(self.base_gold * mult, 4)
                tier_bonus = {0: 0.0, 1: 6.0, 2: 12.0, 3: 20.0}[tier]
                if tier_bonus > 0:
                    self._award_subgoal("bellows_infused", tier_bonus)
                self.over = True
                need_tier = 3 if "strict_tier3_order" not in self.off else 1
                if tier >= need_tier:
                    self.completed = True
                    self.tell(
                        "completed_tier3_order" if need_tier == 3 else "completed_relaxed_order",
                        effect=self.effect,
                        tier=tier,
                        dist_to_target=round(self.dist_to_target(), 3),
                    )
                else:
                    self.completed = False
                    self.tell(
                        "order_rejected_weak_tier",
                        effect=self.effect,
                        tier=tier,
                        dist_to_target=round(self.dist_to_target(), 3),
                        reason=f"customer ordered Tier III {self.effect}, got Tier {tier}",
                    )
            return

        if event in ("tool_in_cauldron", "ingredient_off_workbench", "bellows_pumped_empty"):
            self.ruined = True
            self.over = True
            self.completed = False
            self.score = 0.0
            self.tell(event, **facts)
            return

        self.tell(event, **facts)

    def tick(self, dt):
        if self.over:
            return
        self.seconds += dt
        if self.seconds + 1e-6 >= self.number["time_limit"]:
            self.over = True
            self.timed_out = True
            self.tell("time is up", reason="added benchmark round clock expired")
