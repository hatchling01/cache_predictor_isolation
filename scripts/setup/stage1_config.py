from pathlib import Path
root=Path(__file__).resolve().parents[2]
text=(root/"configs/baseline/baseline.py").read_text()
text=text.replace('a = p.parse_args()', 'p.add_argument("--roi", action="store_true")\np.add_argument("--expected-exit", type=int, default=0)\na = p.parse_args()')
text=text.replace('s = System()', 's = System()\ns.exit_on_work_items = a.roi')
text=text.replace('Process(cmd=[binary] + a.args, cwd=os.getcwd())', 'Process(cmd=[binary] + a.args, cwd=os.getcwd(), output=os.environ.get("STAGE1_WORKLOAD_OUT", "cout"), errout=os.environ.get("STAGE1_WORKLOAD_ERR", "cerr"))')
start=text.index('event = m5.simulate()')
text=text[:start]+'''def marker(phase):
    if hasattr(m5.core, "stage1Marker"):
        m5.core.stage1Marker(phase)
    print(f"STAGE1_ROI phase={phase} tick={m5.curTick()}", flush=True)

while True:
    event = m5.simulate()
    if a.roi and event.getCause() == "workbegin":
        marker(0)
        m5.stats.dump()
        m5.stats.reset()
        marker(1)
    elif a.roi and event.getCause() == "workend":
        marker(2)
        m5.stats.dump()
        m5.stats.reset()
        marker(3)
    else:
        print(f"STAGE0_EXIT tick={m5.curTick()} cause={event.getCause()} code={event.getCode()}")
        if event.getCause() != "exiting with last active thread context" or event.getCode() != a.expected_exit:
            raise SystemExit(1)
        break
'''
(root/"configs/experiments/stage1/baseline.py").write_text(text)
