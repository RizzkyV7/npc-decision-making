"""
Survival NPC Decision Making
Empat pendekatan Game AI dengan Python Standard Library.
Jalankan: python main.py
"""
from dataclasses import dataclass, replace
from enum import Enum
import random


class Action(str, Enum):
    FLEE = "MELARIKAN DIRI"
    ATTACK = "MENYERANG"
    DEFEND = "BERTAHAN"
    EAT = "MAKAN"
    FORAGE = "MENCARI MAKANAN"
    REST = "ISTIRAHAT"
    GATHER = "MENGUMPULKAN SUMBER DAYA"
    PATROL = "BERPATROLI"


@dataclass
class NPCState:
    health: float = 100.0
    hunger: float = 20.0
    stamina: float = 100.0
    enemy_distance: float = 50.0
    has_weapon: bool = True
    food: int = 2
    materials: int = 0
    is_night: bool = False


def show_state(state):
    print("  STATUS NPC")
    print(f"  HP       [{state.health:6.1f}%]  Hunger [{state.hunger:6.1f}%]")
    print(f"  Stamina  [{state.stamina:6.1f}%]  Enemy  [{state.enemy_distance:5.1f} m]")
    print(f"  Inventory: food={state.food} | material={state.materials} | night={state.is_night}")


# =========================================================
# 1. DECISION TREE
# =========================================================

class DecisionNode:
    def evaluate(self, state):
        raise NotImplementedError


class ConditionNode(DecisionNode):
    def __init__(self, condition, when_true, when_false):
        self.condition = condition
        self.when_true = when_true
        self.when_false = when_false

    def evaluate(self, state):
        branch = self.when_true if self.condition(state) else self.when_false
        return branch.evaluate(state)


class ActionNode(DecisionNode):
    def __init__(self, action):
        self.action = action

    def evaluate(self, state):
        return self.action


class DecisionTreeAgent:
    def __init__(self):
        attack_or_defend = ConditionNode(
            lambda s: s.has_weapon and s.stamina >= 25,
            ActionNode(Action.ATTACK),
            ActionNode(Action.DEFEND)
        )
        threat_response = ConditionNode(
            lambda s: s.health <= 30 or not s.has_weapon,
            ActionNode(Action.FLEE),
            attack_or_defend
        )
        food_response = ConditionNode(
            lambda s: s.food > 0,
            ActionNode(Action.EAT),
            ActionNode(Action.FORAGE)
        )
        survival_needs = ConditionNode(
            lambda s: s.hunger >= 70,
            food_response,
            ConditionNode(
                lambda s: s.stamina <= 25 or s.is_night,
                ActionNode(Action.REST),
                ConditionNode(
                    lambda s: s.materials < 5,
                    ActionNode(Action.GATHER),
                    ActionNode(Action.PATROL)
                )
            )
        )
        self.root = ConditionNode(
            lambda s: s.enemy_distance <= 12,
            threat_response,
            ConditionNode(
                lambda s: s.health <= 25 and s.food > 0,
                ActionNode(Action.EAT),
                survival_needs
            )
        )

    def decide(self, state):
        return self.root.evaluate(state)


# =========================================================
# 2. BEHAVIOUR TREE
# =========================================================

class Status(Enum):
    SUCCESS = 1
    FAILURE = 2


class BTNode:
    def tick(self, state):
        raise NotImplementedError


class BTCondition(BTNode):
    def __init__(self, condition):
        self.condition = condition

    def tick(self, state):
        return Status.SUCCESS if self.condition(state) else Status.FAILURE


class BTAction(BTNode):
    def __init__(self, action, agent):
        self.action = action
        self.agent = agent

    def tick(self, state):
        self.agent.selected_action = self.action
        return Status.SUCCESS


class Sequence(BTNode):
    def __init__(self, *children):
        self.children = children

    def tick(self, state):
        for child in self.children:
            if child.tick(state) != Status.SUCCESS:
                return Status.FAILURE
        return Status.SUCCESS


class Selector(BTNode):
    def __init__(self, *children):
        self.children = children

    def tick(self, state):
        for child in self.children:
            if child.tick(state) == Status.SUCCESS:
                return Status.SUCCESS
        return Status.FAILURE


class BehaviourTreeAgent:
    def __init__(self):
        self.selected_action = None
        emergency = Sequence(
            BTCondition(lambda s: s.enemy_distance <= 12 and
                        (s.health <= 30 or not s.has_weapon)),
            BTAction(Action.FLEE, self)
        )
        combat = Sequence(
            BTCondition(lambda s: s.enemy_distance <= 12),
            Selector(
                Sequence(
                    BTCondition(lambda s: s.has_weapon and s.stamina >= 25),
                    BTAction(Action.ATTACK, self)
                ),
                BTAction(Action.DEFEND, self)
            )
        )
        eat = Sequence(
            BTCondition(lambda s: s.hunger >= 70 and s.food > 0),
            BTAction(Action.EAT, self)
        )
        forage = Sequence(
            BTCondition(lambda s: s.hunger >= 70 and s.food <= 0),
            BTAction(Action.FORAGE, self)
        )
        rest = Sequence(
            BTCondition(lambda s: s.stamina <= 25 or s.is_night),
            BTAction(Action.REST, self)
        )
        gather = Sequence(
            BTCondition(lambda s: s.materials < 5 and s.stamina >= 30),
            BTAction(Action.GATHER, self)
        )
        self.root = Selector(
            emergency, combat, eat, forage, rest, gather,
            BTAction(Action.PATROL, self)
        )

    def decide(self, state):
        self.selected_action = None
        self.root.tick(state)
        return self.selected_action or Action.PATROL


# =========================================================
# 3. FUZZY LOGIC - MAMDANI + CENTROID
# =========================================================

def triangular(x, a, b, c):
    if x == b:
        return 1.0
    if x <= a or x >= c:
        return 0.0
    if x < b:
        return (x - a) / (b - a)
    return (c - x) / (c - b)


def trapezoidal(x, a, b, c, d):
    if b <= x <= c:
        return 1.0
    if a < x < b:
        return (x - a) / (b - a)
    if c < x < d:
        return (d - x) / (d - c)
    if a == b and x <= b:
        return 1.0
    if c == d and x >= c:
        return 1.0
    return 0.0


def membership_low(value, good_limit, bad_limit):
    if value <= good_limit:
        return 1.0
    if value >= bad_limit:
        return 0.0
    return (bad_limit - value) / (bad_limit - good_limit)


def membership_high(value, low_limit, high_limit):
    if value <= low_limit:
        return 0.0
    if value >= high_limit:
        return 1.0
    return (value - low_limit) / (high_limit - low_limit)


class FuzzyLogicAgent:
    """Inferensi Mamdani: fuzzifikasi, rule AND-min, agregasi max, centroid."""

    OUTPUT_SETS = {
        "FLEE": lambda x: trapezoidal(x, 0, 0, 12, 25),
        "DEFEND": lambda x: triangular(x, 18, 32, 46),
        "ATTACK": lambda x: triangular(x, 38, 52, 66),
        "EAT": lambda x: triangular(x, 58, 68, 78),
        "FORAGE": lambda x: triangular(x, 70, 80, 90),
        "REST": lambda x: triangular(x, 82, 91, 98),
        "GATHER": lambda x: trapezoidal(x, 92, 98, 100, 100),
    }

    def decide(self, state):
        health_critical = membership_low(state.health, 20, 45)
        health_safe = membership_high(state.health, 45, 80)
        danger = max(0.0, min(100.0, (20.0 - state.enemy_distance) * 5.0))
        danger_high = membership_high(danger, 35, 75)
        danger_low = membership_low(danger, 20, 55)
        hunger_high = membership_high(state.hunger, 45, 80)
        hunger_low = membership_low(state.hunger, 35, 65)
        stamina_low = membership_low(state.stamina, 25, 55)
        resource_low = 1.0 if state.materials < 5 else 0.0

        rules = [
            ("FLEE", min(health_critical, danger_high)),
            ("FLEE", min(1.0 if not state.has_weapon else 0.0, danger_high)),
            ("DEFEND", min(health_safe, danger_high)),
            ("ATTACK", min(health_safe, danger_high,
                           1.0 if state.has_weapon and state.stamina >= 25 else 0.0)),
            ("EAT", min(hunger_high, danger_low, 1.0 if state.food > 0 else 0.0)),
            ("FORAGE", min(hunger_high, danger_low, 1.0 if state.food <= 0 else 0.0)),
            ("REST", min(stamina_low, danger_low)),
            ("GATHER", min(resource_low, danger_low, hunger_low,
                           1.0 if state.stamina >= 30 and not state.is_night else 0.0)),
            ("REST", 1.0 if state.is_night and danger_low > 0 else 0.0),
        ]

        activation = {name: 0.0 for name in self.OUTPUT_SETS}
        for label, strength in rules:
            activation[label] = max(activation[label], strength)

        numerator = 0.0
        denominator = 0.0
        for x in range(101):
            aggregated = 0.0
            for label, strength in activation.items():
                clipped = min(strength, self.OUTPUT_SETS[label](float(x)))
                aggregated = max(aggregated, clipped)
            numerator += x * aggregated
            denominator += aggregated

        if denominator == 0:
            return Action.PATROL

        crisp = numerator / denominator
        if crisp < 25:
            return Action.FLEE
        if crisp < 39:
            return Action.DEFEND
        if crisp < 57:
            return Action.ATTACK
        if crisp < 74:
            return Action.EAT
        if crisp < 84:
            return Action.FORAGE
        if crisp < 94:
            return Action.REST
        return Action.GATHER


# =========================================================
# 4. MARKOV CHAIN - TRANSISI ADAPTIF
# =========================================================

class MarkovState(str, Enum):
    PATROL = "PATROL"
    COMBAT = "COMBAT"
    FLEE = "FLEE"
    FORAGE = "FORAGE"
    REST = "REST"
    GATHER = "GATHER"


class MarkovAgent:
    def __init__(self, seed=7):
        self.rng = random.Random(seed)
        self.current_state = MarkovState.PATROL
        self.base = {
            MarkovState.PATROL: {
                MarkovState.PATROL: 0.35, MarkovState.COMBAT: 0.05,
                MarkovState.FLEE: 0.05, MarkovState.FORAGE: 0.25,
                MarkovState.REST: 0.15, MarkovState.GATHER: 0.15
            },
            MarkovState.COMBAT: {
                MarkovState.PATROL: 0.10, MarkovState.COMBAT: 0.45,
                MarkovState.FLEE: 0.25, MarkovState.FORAGE: 0.02,
                MarkovState.REST: 0.08, MarkovState.GATHER: 0.10
            },
            MarkovState.FLEE: {
                MarkovState.PATROL: 0.25, MarkovState.COMBAT: 0.05,
                MarkovState.FLEE: 0.35, MarkovState.FORAGE: 0.10,
                MarkovState.REST: 0.20, MarkovState.GATHER: 0.05
            },
            MarkovState.FORAGE: {
                MarkovState.PATROL: 0.20, MarkovState.COMBAT: 0.05,
                MarkovState.FLEE: 0.05, MarkovState.FORAGE: 0.40,
                MarkovState.REST: 0.15, MarkovState.GATHER: 0.15
            },
            MarkovState.REST: {
                MarkovState.PATROL: 0.30, MarkovState.COMBAT: 0.05,
                MarkovState.FLEE: 0.05, MarkovState.FORAGE: 0.20,
                MarkovState.REST: 0.25, MarkovState.GATHER: 0.15
            },
            MarkovState.GATHER: {
                MarkovState.PATROL: 0.25, MarkovState.COMBAT: 0.05,
                MarkovState.FLEE: 0.05, MarkovState.FORAGE: 0.20,
                MarkovState.REST: 0.15, MarkovState.GATHER: 0.30
            }
        }

    def transition_probabilities(self, state):
        weights = dict(self.base[self.current_state])
        if state.enemy_distance <= 12:
            if state.health <= 30 or not state.has_weapon:
                weights[MarkovState.FLEE] *= 12
                weights[MarkovState.COMBAT] *= 0.1
            else:
                weights[MarkovState.COMBAT] *= 8
                weights[MarkovState.FLEE] *= 1.5
            weights[MarkovState.FORAGE] *= 0.05
            weights[MarkovState.REST] *= 0.05
            weights[MarkovState.GATHER] *= 0.05

        if state.hunger >= 70 and state.enemy_distance > 12:
            weights[MarkovState.FORAGE] *= 5 if state.food <= 0 else 2
        if (state.stamina <= 25 or state.is_night) and state.enemy_distance > 12:
            weights[MarkovState.REST] *= 5

        total = sum(weights.values())
        return {key: value / total for key, value in weights.items()}

    def decide(self, state):
        probabilities = self.transition_probabilities(state)
        roll = self.rng.random()
        cumulative = 0.0
        for next_state, probability in probabilities.items():
            cumulative += probability
            if roll <= cumulative:
                self.current_state = next_state
                break

        mapping = {
            MarkovState.PATROL: Action.PATROL,
            MarkovState.COMBAT: Action.ATTACK if state.has_weapon and state.stamina >= 25 else Action.DEFEND,
            MarkovState.FLEE: Action.FLEE,
            MarkovState.FORAGE: Action.EAT if state.food > 0 and state.hunger >= 50 else Action.FORAGE,
            MarkovState.REST: Action.REST,
            MarkovState.GATHER: Action.GATHER
        }
        if state.enemy_distance <= 12 and (state.health <= 30 or not state.has_weapon):
            return Action.FLEE
        return mapping[self.current_state]


# =========================================================
# 5. EFEK AKSI DAN PERUBAHAN KONDISI
# =========================================================

def apply_action(state, action):
    updated = replace(state)
    updated.hunger = min(100.0, updated.hunger + 8.0)

    if action == Action.FLEE:
        updated.stamina = max(0.0, updated.stamina - 18)
        updated.enemy_distance = min(50.0, updated.enemy_distance + 25)
    elif action == Action.ATTACK:
        updated.stamina = max(0.0, updated.stamina - 20)
        updated.health = max(0.0, updated.health - 8)
        updated.enemy_distance = min(50.0, updated.enemy_distance + 8)
    elif action == Action.DEFEND:
        updated.stamina = max(0.0, updated.stamina - 10)
        updated.health = max(0.0, updated.health - 3)
        updated.enemy_distance = min(50.0, updated.enemy_distance + 5)
    elif action == Action.EAT and updated.food > 0:
        updated.food -= 1
        updated.hunger = max(0.0, updated.hunger - 45)
        updated.health = min(100.0, updated.health + 5)
    elif action == Action.FORAGE:
        updated.food += 1
        updated.stamina = max(0.0, updated.stamina - 12)
    elif action == Action.REST:
        updated.stamina = min(100.0, updated.stamina + 35)
        updated.health = min(100.0, updated.health + 3)
    elif action == Action.GATHER:
        updated.materials += 2
        updated.stamina = max(0.0, updated.stamina - 12)
    elif action == Action.PATROL:
        updated.stamina = max(0.0, updated.stamina - 5)
    return updated


# =========================================================
# 6. PENGUJIAN BERBAGAI SKENARIO
# =========================================================

def run_scenarios():
    scenarios = [
        ("Kondisi aman pada siang hari",
         NPCState(100, 20, 90, 50, True, 2, 0, False)),
        ("NPC kelaparan tanpa persediaan makanan",
         NPCState(80, 90, 65, 45, True, 0, 1, False)),
        ("NPC diserang musuh saat kondisi prima",
         NPCState(90, 25, 85, 8, True, 2, 2, False)),
        ("Health kritis ketika musuh mendekat",
         NPCState(18, 45, 40, 5, True, 1, 0, False)),
        ("Malam hari dengan stamina rendah",
         NPCState(65, 35, 15, 40, False, 1, 2, True)),
    ]
    agents = [
        ("Decision Tree", DecisionTreeAgent()),
        ("Behaviour Tree", BehaviourTreeAgent()),
        ("Fuzzy Logic", FuzzyLogicAgent()),
        ("Markov System", MarkovAgent(seed=21)),
    ]

    print("\n" + "#" * 76)
    print(" FIELD TEST / NPC DECISION REPORT")
    print("#" * 76)
    for index, (title, state) in enumerate(scenarios, start=1):
        print(f"\n[ TEST {index:02d} ] {title.upper()}")
        show_state(state)
        print("  HASIL KEPUTUSAN")
        for name, agent in agents:
            action = agent.decide(state)
            print(f"    {name:<16} -> {action.value}")


# =========================================================
# 7. SIMULASI NPC SELAMA ENAM RONDE
# =========================================================

def run_simulation():
    print("\n" + "#" * 76)
    print(" LIVE SURVIVAL LOG / 6 CYCLE MONITOR")
    print("#" * 76)
    agents = [
        ("Decision Tree", DecisionTreeAgent()),
        ("Behaviour Tree", BehaviourTreeAgent()),
        ("Fuzzy Logic", FuzzyLogicAgent()),
        ("Markov System", MarkovAgent(seed=14)),
    ]
    states = {
        name: NPCState(health=100, hunger=25, stamina=85,
                       enemy_distance=45, food=1, materials=0)
        for name, _ in agents
    }
    events = {
        1: ("Area aman", None, False),
        2: ("NPC mulai merasa lapar", None, False),
        3: ("Musuh mendekat", 8, False),
        4: ("Ancaman masih berada di sekitar", 10, False),
        5: ("Malam tiba", 40, True),
        6: ("NPC bertahan pada malam hari", 45, True),
    }

    for round_number, (description, enemy_distance, is_night) in events.items():
        print(f"\n{'-' * 76}")
        print(f" CYCLE {round_number:02d} :: {description.upper()}")
        print("-" * 76)
        for name, agent in agents:
            state = states[name]
            if enemy_distance is not None:
                state.enemy_distance = enemy_distance
            state.is_night = is_night
            if state.health <= 0:
                print(f"  {name:<16}: NPC tidak dapat melanjutkan (Health 0)")
                continue

            action = agent.decide(state)
            states[name] = apply_action(state, action)
            updated = states[name]
            print(f"  [{name.upper():<16}] ACTION : {action.value}")
            print(
                f"   -> HP {updated.health:5.1f} | HUNGER {updated.hunger:5.1f} | "
                f"ENERGY {updated.stamina:5.1f} | FOOD {updated.food} | "
                f"MAT {updated.materials}"
            )


# =========================================================
# 8. PEMERIKSAAN DASAR
# =========================================================

def run_checks():
    agents = [
        DecisionTreeAgent(),
        BehaviourTreeAgent(),
        FuzzyLogicAgent(),
        MarkovAgent(seed=42),
    ]
    critical = NPCState(health=15, hunger=30, stamina=60,
                        enemy_distance=5, has_weapon=True)
    for agent in agents:
        action = agent.decide(critical)
        assert isinstance(action, Action), "Agent harus menghasilkan Action"

    markov = MarkovAgent(seed=42)
    probabilities = markov.transition_probabilities(critical)
    assert abs(sum(probabilities.values()) - 1.0) < 1e-9
    assert all(value >= 0 for value in probabilities.values())
    print("[OK] Semua agent menghasilkan aksi yang valid.")
    print("[OK] Probabilitas transisi Markov valid dan berjumlah 1.0.")


def main():
    print("\n" + "=" * 76)
    print("        SURVIVAL SIMULATOR :: AUTONOMOUS NPC LAB")
    print("        Decision Intelligence Console / Python")
    print("=" * 76)
    run_checks()
    run_scenarios()
    run_simulation()
    print("\n" + "=" * 76)
    print(" SESSION CLOSED - seluruh simulasi telah selesai.")
    print("=" * 76)


if __name__ == "__main__":
    main()
