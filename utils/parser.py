# utils/parser.py
import re

def parse_jobs_first_to_ir_base(nl: str):
    machine_ids = sorted({m.group(0) for m in re.finditer(r"\bM\d+\b", nl)})
    jobs = []

    for jm in re.finditer(r"(?m)^(J\d+):\s*(.*?)\s*(?=^J\d+:|\Z)", nl, flags=re.S|re.M):
        jid = jm.group(1)
        ops = []
        op_idx = 0
        for om in re.finditer(r"(\bM\d+\b):(\d+)", jm.group(2)):
            mid = om.group(1)
            dur = int(om.group(2))
            oid = f"{jid}O{op_idx}"
            ops.append({"id": oid, "duration": dur, "machine": mid})
            op_idx += 1
        if ops:
            jobs.append({"id": jid, "ops": ops})

    # Ràng buộc từ C:
    constraints = {"no_overlap": True}
    c_match = re.search(r"C:\s*max=(\d+)\s*;\s*lock=([^;]+)", nl)
    if c_match:
        constraints["max_makespan"] = int(c_match.group(1))
        lock_str = c_match.group(2)
        locks = [(a.strip(), b.strip()) for l in lock_str.split(';') if '>' in l for a, b in [l.split('>')]]
        if locks:
            constraints["lock_ops"] = locks

    # Policy
    policy = {"var_order": "spt"} if "ưu tiên job ngắn trước" in nl else None

    return {
        "machines": machine_ids,
        "jobs": sorted(jobs, key=lambda j: int(re.findall(r"\d+", j["id"])[0])),
        "constraints": constraints,
        "policy": policy
    }