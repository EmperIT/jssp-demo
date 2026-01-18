# utils/solver.py
from ortools.sat.python import cp_model
from jssp.ir import IR

def solve_jssp(ir: IR):
    model = cp_model.CpModel()
    horizon = sum(op.duration for job in ir.jobs for op in job.ops)
    
    starts = {}
    ends = {}
    intervals = {}
    for job in ir.jobs:
        for op in job.ops:
            oid = op.id
            starts[oid] = model.NewIntVar(0, horizon, f"start_{oid}")
            ends[oid] = model.NewIntVar(0, horizon, f"end_{oid}")
            intervals[oid] = model.NewIntervalVar(starts[oid], op.duration, ends[oid], f"interval_{oid}")
    
    # Precedence
    for job in ir.jobs:
        for i in range(len(job.ops) - 1):
            model.Add(ends[job.ops[i].id] <= starts[job.ops[i+1].id])
    
    # No overlap
    machine_intervals = {m: [] for m in ir.machines}
    for job in ir.jobs:
        for op in job.ops:
            m = op.machine
            machine_intervals[m].append(intervals[op.id])
    for m, ints in machine_intervals.items():
        model.AddNoOverlap(ints)
    
    # Makespan
    makespan = model.NewIntVar(0, horizon, "makespan")
    for job in ir.jobs:
        model.Add(makespan >= ends[job.ops[-1].id])
    model.Minimize(makespan)
    
    solver = cp_model.CpSolver()
    status = solver.Solve(model)
    if status == cp_model.OPTIMAL:
        schedule = {op.id: (solver.Value(starts[op.id]), solver.Value(ends[op.id])) for job in ir.jobs for op in job.ops}
        return schedule, solver.Value(makespan)
    return None, None