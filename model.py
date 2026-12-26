"""Solver model for Meridian Logistics night-shift assignment.

Instance token: FG-CF51090C9F
Solver: Z3 (z3-solver Python API)

This model is transcribed from the prose BRIEF, not from the stale data block:
Section G waives Section F, so J15 is allowed on M1 as well as M5.
"""

from z3 import Bool, Int, Sum, If, Not, And, Optimize, sat

INSTANCE = "FG-CF51090C9F"

JOBS = [f"J{i}" for i in range(1, 19)]
LINES = ["M1", "M2", "M3", "M4", "M5", "M6"]
# Tier / priority number: lower number = strictly higher priority.
TIER = {"M1": 1, "M2": 2, "M3": 3, "M4": 4, "M5": 5, "M6": 6}

COST = {
    "J1":  {"M1": 9,  "M2": 7,  "M3": 1,  "M4": 7,  "M5": 8,  "M6": 11},
    "J2":  {"M1": 10, "M2": 2,  "M3": 13, "M4": 8,  "M5": 12, "M6": 13},
    "J3":  {"M1": 1,  "M2": 12, "M3": 13, "M4": 7,  "M5": 7,  "M6": 10},
    "J4":  {"M1": 11, "M2": 13, "M3": 10, "M4": 9,  "M5": 10, "M6": 2},
    "J5":  {"M1": 1,  "M2": 2,  "M3": 10, "M4": 7,  "M5": 9,  "M6": 12},
    "J6":  {"M1": 11, "M2": 13, "M3": 13, "M4": 12, "M5": 3,  "M6": 10},
    "J7":  {"M1": 8,  "M2": 11, "M3": 3,  "M4": 12, "M5": 11, "M6": 13},
    "J8":  {"M1": 1,  "M2": 13, "M3": 12, "M4": 10, "M5": 11, "M6": 13},
    "J9":  {"M1": 9,  "M2": 11, "M3": 9,  "M4": 12, "M5": 2,  "M6": 10},
    "J10": {"M1": 7,  "M2": 10, "M3": 13, "M4": 3,  "M5": 7,  "M6": 7},
    "J11": {"M1": 12, "M2": 8,  "M3": 2,  "M4": 13, "M5": 11, "M6": 8},
    "J12": {"M1": 8,  "M2": 3,  "M3": 9,  "M4": 8,  "M5": 12, "M6": 9},
    "J13": {"M1": 1,  "M2": 11, "M3": 12, "M4": 11, "M5": 8,  "M6": 9},
    "J14": {"M1": 12, "M2": 10, "M3": 7,  "M4": 1,  "M5": 11, "M6": 8},
    "J15": {"M1": 1,  "M2": 10, "M3": 12, "M4": 8,  "M5": 9,  "M6": 7},
    "J16": {"M1": 10, "M2": 8,  "M3": 13, "M4": 11, "M5": 1,  "M6": 10},
    "J17": {"M1": 7,  "M2": 10, "M3": 11, "M4": 2,  "M5": 10, "M6": 13},
    "J18": {"M1": 8,  "M2": 13, "M3": 12, "M4": 10, "M5": 11, "M6": 2},
}

# Section B eligibility, reconciled with Section G (J15 keeps M1 and M5).
ELIGIBLE = {
    "J1":  ["M1", "M3"],
    "J2":  ["M2", "M3", "M4", "M5"],
    "J3":  ["M1", "M6"],
    "J4":  ["M3", "M4", "M6"],
    "J5":  ["M1", "M2", "M6"],
    "J6":  ["M2", "M3", "M5", "M6"],
    "J7":  ["M1", "M3", "M5", "M6"],
    "J8":  ["M1", "M3", "M6"],
    "J9":  ["M1", "M2", "M3", "M5"],
    "J10": ["M3", "M4", "M5"],
    "J11": ["M2", "M3", "M4", "M5"],
    "J12": ["M2", "M3"],
    "J13": ["M1", "M2"],
    "J14": ["M3", "M4", "M6"],
    "J15": ["M1", "M5"],  # Section G waives Section F
    "J16": ["M3", "M5", "M6"],
    "J17": ["M1", "M2", "M4", "M5"],
    "J18": ["M1", "M6"],
}

# Section C separations.
CONFLICTS = [
    ("J11", "J14"),
    ("J17", "J8"),
    ("J1", "J3"),
    ("J7", "J9"),
    ("J15", "J17"),
]

# Section D precedence: first job must be on a strictly lower tier number
# (higher priority) than second job.
PRECEDENCE = [
    ("J15", "J4"),
    ("J15", "J17"),
    ("J12", "J4"),
    ("J5", "J9"),
]

CAPACITY = 4                     # Section A
EXACT_CARDINALITY = ("M2", 3)    # Section E2
TARGET = 33                      # OBJECTIVE upper bound

# One Boolean x[job, line] is true iff the job is assigned to that line.
x = {}
for j in JOBS:
    for m in LINES:
        v = Bool(f"x_{j}_{m}")
        x[j, m] = v
        if m not in ELIGIBLE[j]:
            # Clearance / eligibility: a non-cleared pair is forbidden.
            pass

opt = Optimize()

# Each job is assigned to exactly one line.
for j in JOBS:
    opt.add(Sum([If(x[j, m], 1, 0) for m in LINES]) == 1)
    for m in LINES:
        if m not in ELIGIBLE[j]:
            opt.add(Not(x[j, m]))

# Line integer tier for precedence constraints.
tier_of_job = {
    j: Sum([If(x[j, m], TIER[m], 0) for m in LINES])
    for j in JOBS
}

# Section A: at most four jobs on every line.
for m in LINES:
    opt.add(Sum([If(x[j, m], 1, 0) for j in JOBS]) <= CAPACITY)

# Section C: conflicting jobs cannot share a line.
for a, b in CONFLICTS:
    for m in LINES:
        opt.add(Not(And(x[a, m], x[b, m])))

# Section D: strictly higher-priority tier means smaller tier number.
for higher, lower in PRECEDENCE:
    opt.add(tier_of_job[higher] < tier_of_job[lower])

# Section E2: M2 must run exactly three jobs.
m2, m2_count = EXACT_CARDINALITY
opt.add(Sum([If(x[j, m2], 1, 0) for j in JOBS]) == m2_count)

# Section E is a distractor and is deliberately NOT encoded.

total_cost = Sum([
    If(x[j, m], COST[j][m], 0)
    for j in JOBS
    for m in LINES
])

# Objective target from the brief: total cost <= 33.
opt.add(total_cost <= TARGET)
opt.minimize(total_cost)

result = opt.check()
assert result == sat, "No feasible assignment found"

model = opt.model()
assignment = {}
for j in JOBS:
    chosen = [m for m in LINES if model.evaluate(x[j, m], model_completion=True)]
    assert len(chosen) == 1
    assignment[j] = chosen[0]

objective = sum(COST[j][assignment[j]] for j in JOBS)
print("INSTANCE:", INSTANCE)
print("ASSIGNMENT:", assignment)
print("OBJECTIVE:", objective)
print("COST BY JOB:", {j: COST[j][assignment[j]] for j in JOBS})
print("LINE LOADS:", {m: sum(1 for j in JOBS if assignment[j] == m) for m in LINES})
