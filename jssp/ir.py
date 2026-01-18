from pydantic import BaseModel, Field, validator
from typing import List, Tuple, Dict, Optional, Literal, Set, Union

class Operation(BaseModel):
    id: str
    duration: int
    machine: Optional[str] = None
    eligible_machines: Optional[List[str]] = None
    release_date: Optional[int] = None
    time_windows: Optional[List[List[int]]] = None
    no_wait_next: Optional[bool] = None

class Job(BaseModel):
    id: str
    ops: List[Operation]
    precedence: List[Tuple[str, str]] = []
    release_date: Optional[int] = None
    due_date: Optional[int] = None

class Objective(BaseModel):
    type: Literal["minimize_makespan"] = "minimize_makespan"
    secondary: Optional[Dict] = None

class Policy(BaseModel):
    var_order: Optional[Literal["mwkr","lpt","spt","lst"]] = None
    value_order: Optional[Literal["lpt","spt","random"]] = None
    machine_priorities: Optional[Dict[str,int]] = None
    pairwise_priorities: Optional[List[Tuple[str,str,Literal["prefer_first","prefer_second"]]]] = None

class Constraints(BaseModel):
    no_overlap: bool = True
    no_wait: Optional[Union[bool, List[str]]] = None
    max_makespan: Optional[int] = None
    lock_ops: Optional[List[Tuple[str, str]]] = None
    forbidden_machines: Optional[Dict[str, List[str]]] = None

class IR(BaseModel):
    ir_version: str = "1.1"
    machines: List[str]
    machine_calendars: Optional[Dict[str, List[List[int]]]] = None
    jobs: List[Job]
    objective: Objective = Objective()
    constraints: Constraints = Field(default_factory=Constraints)
    setup_time: Optional[Dict[str, Dict[str, int]]] = None
    policy: Optional[Policy] = None

    @validator("jobs")
    def validate_jobs(cls, jobs, values):
        machines = set(values.get("machines", []))
        cal = values.get("machine_calendars", None)
        if cal:
            for mc, spans in cal.items():
                assert mc in machines, f"calendar for unknown machine {mc}"
                for a,b in spans:
                    assert 0 <= a < b, f"bad window {a,b} on {mc}"
        seen: Set[str] = set()
        for j in jobs:
            if j.release_date is not None: assert j.release_date >= 0
            if j.due_date is not None: assert j.due_date >= 0
            for op in j.ops:
                assert op.duration > 0
                if op.machine is not None:
                    assert op.machine in machines, f"{op.id}: unknown machine {op.machine}"
                if op.eligible_machines:
                    for mc in op.eligible_machines: assert mc in machines
                    if op.machine is not None:
                        assert op.machine in op.eligible_machines
                if op.time_windows:
                    for a,b in op.time_windows: assert 0 <= a < b
                assert op.id not in seen, f"duplicate op {op.id}"
                seen.add(op.id)
            # acyclicity check
            adj = {}
            for a,b in j.precedence: adj.setdefault(a, []).append(b)
            temp, perm = set(), set()
            def dfs(u):
                if u in perm: return
                if u in temp: raise ValueError(f"precedence cycle in job {j.id}")
                temp.add(u)
                for v in adj.get(u, []): dfs(v)
                temp.remove(u); perm.add(u)
            for op in j.ops: dfs(op.id)
        return jobs

    @validator("constraints")
    def validate_constraints(cls, cons: Constraints, values):
        job_ids = {j.id for j in values.get("jobs", [])} if values.get("jobs") else set()
        machines = set(values.get("machines", []))

        if isinstance(cons.no_wait, list):
            for item in cons.no_wait:
                assert (item in job_ids) or (item == "all"), f"no_wait unknown job '{item}'"

        if cons.lock_ops:
            op_ids: Set[str] = set()
            for j in values.get("jobs", []):
                for op in j.ops: op_ids.add(op.id)
            for a,b in cons.lock_ops:
                assert a in op_ids and b in op_ids, f"lock_ops unknown ({a},{b})"

        if cons.forbidden_machines:
            op_ids: Set[str] = set()
            for j in values.get("jobs", []):
                for op in j.ops: op_ids.add(op.id)
            for oid, mlist in cons.forbidden_machines.items():
                assert oid in op_ids, f"forbid unknown op {oid}"
                for mc in mlist: assert mc in machines, f"forbid {mc} not in machines"

        if cons.max_makespan is not None:
            assert isinstance(cons.max_makespan, int) and cons.max_makespan >= 0
        fmap = cons.forbidden_machines or {}
        for j in values.get("jobs", []):
            for op in j.ops:
                if op.machine and op.id in fmap and op.machine in set(fmap[op.id]):
                    raise ValueError(f"{op.id} fixed on {op.machine} but forbidden")
        return cons

def validate_ir_json(txt: str):
    import json
    try:
        obj = json.loads(txt)
        ir = IR.parse_obj(obj)
        return True, ir, ""
    except Exception as e:
        return False, None, str(e)
