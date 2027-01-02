"""Cross-check the recorded packet without Kit or a network connection."""

from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import unittest

from env.rules import layout
from sweep import replay, spans

ROOT = Path(__file__).resolve().parents[1]
R = ROOT / "results"
SEEDS = json.loads((ROOT / "task.json").read_text())["seeds"]
CONDITIONS = ("win", "lose", "lose_rule_off", "shortcut")


def table(name):
    with (R / (name + ".csv")).open(newline="") as f:
        return list(csv.DictReader(f))


def data(name):
    return json.loads((R / (name + ".json")).read_text())


class Evidence(unittest.TestCase):
    def test_full_matrix(self):
        trials = table("trials")
        want = Counter((str(i), c) for i in SEEDS for c in CONDITIONS)
        for rows in [trials, table("audit")]:
            self.assertEqual(Counter((r["seed"], r["condition"]) for r in rows), want)
        for i in SEEDS:
            group = [r for r in trials if int(r["seed"]) == i]
            self.assertEqual(len({r["start"] for r in group}), 1)
            for r in group:
                self.assertEqual(int(r["completed"]), r["condition"] in ("win","lose_rule_off"))

    def test_events_against_table(self):
        audits = {(r["seed"],r["condition"]):r for r in table("audit")}
        for row in table("trials"):
            cond = row["condition"]
            audit = audits[row["seed"], cond]
            path = ROOT / row["trace_ref"]
            trace = [json.loads(line) for line in path.read_text().splitlines()]
            self.assertEqual(trace[0]["seed"], int(row["seed"]))
            self.assertEqual(trace[0]["disabled"], ["inflow"] if cond=="lose_rule_off" else [])
            self.assertEqual(trace[-1]["event"], row["notes"])
            self.assertEqual(trace[-1]["event"], audit["end"])
            self.assertEqual(trace[-1]["points"], int(row["benchmark_score"]))
            self.assertEqual(trace[-1]["t"], float(row["seconds"]))
            self.assertAlmostEqual(trace[-1]["water"],float(audit["water"]),places=5)
            self.assertEqual(int(audit["duration_steps"]),round(trace[-1]["t"]*500))

    def test_repeated_states(self):
        a=data("repeat")
        self.assertEqual(a["equal"],a["total"])
        self.assertEqual(a["total"],4*len(SEEDS))
        expected={f"{p}-{s}.npz" for s in SEEDS for p in ("win","lose","lose-inflow","shortcut")}
        self.assertEqual(set(a["files"]),expected)
        for item in a["files"].values():
            self.assertEqual(item["first"],item["replay"])
        for stem in [f"win-{s}" for s in SEEDS]+["lose-40000","lose-inflow-40000"]:
            name=stem+".npz"
            self.assertEqual(hashlib.sha256((R/"states"/name).read_bytes()).hexdigest(), a["files"][name]["first"])

    def test_prefix_and_counterpart(self):
        audits = {(int(r["seed"]),r["condition"]):r for r in table("audit")}
        rows=table("prefix")
        self.assertCountEqual([int(r["seed"]) for r in rows],SEEDS)
        for row in rows:
            seed=int(row["seed"])
            self.assertEqual(int(row["matched_seed"]), seed^1)
            a,b,c = audits[seed,"lose"], audits[seed,"lose_rule_off"], audits[seed^1,"win"]
            self.assertEqual(int(row["physics_steps"]), min(int(a["duration_steps"]),int(b["duration_steps"])))
            self.assertEqual(row["paired_steps"],c["duration_steps"])
            for key in ("order", "seconds", "balls", "seals"):
                self.assertEqual(b[key],c[key])

    def test_reconstruct_all_splits(self):
        rows=data("sweep")
        self.assertEqual(len(rows)*2,len(SEEDS))
        for row, seed in zip(rows,SEEDS[::2]):
            a,b=row["near_first"],row["bail_first"]
            self.assertEqual({a["seed"],b["seed"]},{seed,seed+1})
            self.assertEqual(spans(a,b),row["intervals"])
            for x,y in [(a,b),(b,a)]:
                self.assertEqual(x["near"],round(1000*layout(x["seed"])["leaks"][0]))
                self.assertEqual(replay(x,x["near"]),("safe",round(x["end"]*1e6),round(x["peak"]*1e6)))
                self.assertNotEqual(replay(y,x["near"])[0],"safe")

    def test_spilled_load(self):
        by={ (r["condition"], r["seed"]):r for r in table("bench") }
        for i in range(15100,15108):
            a,b=by["bail",str(i)],by["spill",str(i)]
            self.assertEqual(a["retained"],"9")
            self.assertEqual(b["retained"],"0")
            self.assertEqual(b["points"],"0")
            self.assertGreaterEqual(float(b["peak_deg"]),60)
            self.assertEqual(by["short_board",str(i)]["near_s"],"")
            self.assertEqual(by["short_bail",str(i)]["retained"],"0")

    def test_work_and_release(self):
        actions=table("actions")
        self.assertEqual(Counter(int(r["seed"]) for r in actions),Counter({seed:6 for seed in SEEDS}))
        for r in actions:
            self.assertGreater(float(r["clear_s"]),float(r["credit_s"]))
            self.assertGreaterEqual(float(r["retreat_m"]),0.205)
            self.assertLessEqual(float(r["body_Ns"]),0.05)
            self.assertGreaterEqual(float(r["hand_Ns"]),0.04)
            self.assertGreaterEqual(float(r["hand_ms"]),18)
            self.assertGreaterEqual(float(r["signed_at_trigger"]),18 if r["station"]=="pail" else 0.024)
            if r["station"]!="pail":
                self.assertGreaterEqual(float(r["held_ms"]),240)

    def test_measured_water(self):
        for row in table("motion"):
            self.assertEqual(row["points"],"100")
            self.assertAlmostEqual(30+float(row["water_in"])-float(row["water_out"]),float(row["final_water"]),places=5)
            self.assertLessEqual(float(row["final_water"]),8.)
            self.assertGreater(float(row["support_Ns"]),0.)

    def test_probes_outside_scoring(self):
        for suite,size in [("bench",48),("guard",32),("build",64)]:
            rows=table(suite)
            self.assertEqual(len(rows),size)
            self.assertTrue(all(int(r["seed"])<20000 for r in rows))
        a=table("alternatives")
        self.assertEqual(Counter(r["condition"] for r in a),Counter({p:16 for p in ("backtrack","detour","first_far","save_trip","one_patch")}))
        for r in a:
            if r["condition"]=="one_patch":
                self.assertEqual(r["off"],"both_patches")
                self.assertEqual(r["ok"],"1")

    def test_mesh_check(self):
        rays=data("surface")
        self.assertEqual(set(rays),{"near","far","pad","peg"})
        for item in rays.values():
            self.assertEqual(item["count"],1200)
            self.assertEqual(item["over_10mm"],0)

    def test_new_layouts(self):
        rows=table("reserve")
        self.assertEqual(Counter(int(r["seed"]) for r in rows),Counter(range(41000,41120)))
        self.assertTrue(set(SEEDS).isdisjoint(range(41000,41120)))
        for r in rows:
            self.assertEqual((r["plan"],r["profile"],r["off"]), ("win","standard",""))
            scene=layout(int(r["seed"]))
            self.assertEqual([float(r["near"]),float(r["far"])],scene["leaks"])
            self.assertEqual(float(r["side_m"]),scene["bay"])
            self.assertEqual(r["end"]=="safe",r["ok"]=="1")
            self.assertLessEqual(float(r["seconds"]),scene["deadline"])
            if r["ok"]=="1":
                self.assertLessEqual(float(r["water"]),scene["goal"])
                self.assertEqual((int(r["releases"]),int(r["points"])),(6,100))
            else:
                self.assertEqual(r["end"],"body_push")
                self.assertGreater(float(r["body_Ns"]),.05)
        expected={41070,41119} if json.loads((ROOT/"task.json").read_text())["robot"]["base"]=="humanoid" else set()
        self.assertEqual({int(r["seed"]) for r in rows if r["ok"]=="0"},expected)

    def test_response_to_timestep_and_load(self):
        rows=table("dynamics")
        want=Counter((c,s) for c in ("light","heavy","fine_win","fine_lose") for s in SEEDS)
        self.assertEqual(Counter((r["condition"],int(r["seed"])) for r in rows),want)
        for r in rows:
            c=r["condition"]
            fine=c.startswith("fine_")
            self.assertEqual(float(r["dt_s"]),0.001 if fine else 0.002)
            self.assertEqual(r["profile"],"standard" if fine else c)
            self.assertEqual(r["off"],"")
            self.assertEqual(r["plan"],"lose" if c=="fine_lose" else "win")
            if c=="fine_lose":
                self.assertIn(r["end"],("sank","bell"))
            elif json.loads((ROOT/"task.json").read_text())["robot"]["base"]=="humanoid" and c=="light" and int(r["seed"]) in (40003,40011):
                self.assertEqual(r["end"],"body_push")
                self.assertGreater(float(r["body_Ns"]),0.05)
            else:
                self.assertEqual(r["end"],"safe")

    def test_two_cpu_models(self):
        original={(r["condition"],r["seed"]):r for r in table("audit")}
        repeats=data("repeat")["files"]
        rows=[r for r in table("portability") if r["condition"]!="chart_only"]
        self.assertEqual(Counter((r["condition"],r["seed"]) for r in rows),Counter(original.keys()))
        for r in rows:
            ref=original[r["condition"],r["seed"]]
            for k in ("seconds","points","water"):
                self.assertAlmostEqual(float(r[k]),float(ref[k]),places=5)
            self.assertEqual(r["end"],ref["end"])
            name=r["condition"].replace("lose_rule_off","lose-inflow")+"-"+r["seed"]+".npz"
            self.assertEqual(r["sha256"],repeats[name]["first"])

    def test_rgb_and_headless(self):
        online=data("online")
        row,=[r for r in table("portability") if r["condition"]=="chart_only"]
        self.assertEqual(row["seed"],"16000")
        self.assertEqual(row["sha256"],(R/"online.sha256").read_text().split()[0])
        self.assertEqual(online["seconds"],float(row["seconds"]))
        self.assertEqual(online["notes"],row["end"])
        self.assertEqual(online["events"][-1]["water"],float(row["water"]))
        self.assertEqual(online["benchmark_score"],int(row["points"]))
