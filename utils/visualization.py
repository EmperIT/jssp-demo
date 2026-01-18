# utils/visualization.py
import matplotlib.pyplot as plt
from jssp.ir import IR

def plot_gantt(schedule, ir: IR, makespan):
    fig, ax = plt.subplots(figsize=(12, 6))
    colors = plt.cm.tab20.colors
    job_colors = {job.id: colors[i % len(colors)] for i, job in enumerate(ir.jobs)}
    
    for job in ir.jobs:
        for op in job.ops:
            start, end = schedule[op.id]
            ax.barh(op.machine, end - start, left=start, color=job_colors[job.id], edgecolor='black')
            ax.text(start + (end - start)/2, op.machine, job.id, ha='center', va='center', color='white')
    
    ax.set_xlabel('Time')
    ax.set_ylabel('Machines')
    ax.set_title(f'Biểu đồ Gantt - Makespan: {makespan}')
    ax.set_yticks(ir.machines)
    ax.set_yticklabels(ir.machines)
    ax.grid(True)
    return fig

def get_stats(schedule, makespan, ir: IR):
    return {
        "Makespan": makespan,
        "Tổng số operations": sum(len(job.ops) for job in ir.jobs),
        "Số máy": len(ir.machines),
    }