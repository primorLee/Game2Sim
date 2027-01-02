"""Committed-artifact quality contract for Moon Sweepers (no simulator needed)."""
import csv
import gzip
import json
import re
import struct
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def jpeg_size(path):
    b = Path(path).read_bytes(); i = 2
    while i + 9 < len(b):
        if b[i] != 0xFF: i += 1; continue
        marker = b[i + 1]; i += 2
        if marker in (0xD8, 0xD9): continue
        size = int.from_bytes(b[i:i + 2], "big")
        if marker in (0xC0, 0xC1, 0xC2, 0xC3): return int.from_bytes(b[i + 5:i + 7], "big"), int.from_bytes(b[i + 3:i + 5], "big")
        i += size
    raise ValueError(f"no JPEG frame header in {path}")


def mp4_dims(path):
    b = Path(path).read_bytes(); pos = 0
    while True:
        at = b.find(b"tkhd", pos)
        if at < 0: raise ValueError(f"no tkhd in {path}")
        start = at - 4; box_size = int.from_bytes(b[start:at], "big"); end = start + box_size
        if end - start >= 84:
            width = int.from_bytes(b[end - 8:end - 4], "big") >> 16; height = int.from_bytes(b[end - 4:end], "big") >> 16
            if width and height: return width, height
        pos = at + 4


def rows(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as f: return list(csv.DictReader(f))


class QualityContract(unittest.TestCase):
    def test_required_pages_and_sections_exist(self):
        for name in ("README.md","RULES.md","ASSETS.md","NOTES.md","QUALITY.md","task.json"): self.assertTrue((ROOT/name).is_file(), name)
        self.assertIn("## Task", (ROOT/"README.md").read_text(encoding="utf-8")); self.assertIn("## Results", (ROOT/"README.md").read_text(encoding="utf-8"))
        self.assertIn("## Rules", (ROOT/"RULES.md").read_text(encoding="utf-8")); self.assertIn("## Scoring, start, and end", (ROOT/"RULES.md").read_text(encoding="utf-8"))

    def test_task_metadata_is_consistent(self):
        t=json.loads((ROOT/"task.json").read_text(encoding="utf-8"))
        self.assertEqual(t["id"],"moon-sweepers-dust-recovery"); self.assertEqual(t["game"],"Moon Sweepers")
        self.assertEqual(t["seeds"],list(range(16))); self.assertEqual(t["plans"],{"win":"sweep_and_seal","shortcut":"direct_dust_shortcut"})
        self.assertIn("direct_dust_handling",t["prohibited_events"]); self.assertIn("why_no_rule_off",t)

    def test_readme_results_match_trial_table(self):
        text=(ROOT/"README.md").read_text(encoding="utf-8")
        self.assertIn("<!-- results -->",text); self.assertIn("<!-- /results -->",text)
        self.assertIn("16/16",text); self.assertIn("0/16",text); self.assertIn("327.38",text)

    def test_240_layouts_have_no_problem(self):
        r=rows(ROOT/"results/layouts.csv"); self.assertEqual(len(r),240)
        self.assertEqual([x["seed"] for x in r if x["problems"]],[])
        self.assertEqual(len({x["min_clearance_m"] for x in r}) > 10, True)

    def test_official_trials_have_expected_outcomes(self):
        r=rows(ROOT/"results/trials.csv"); self.assertEqual(len(r),32)
        w=[x for x in r if x["condition"]=="win"]; s=[x for x in r if x["condition"]=="shortcut"]
        self.assertEqual(len(w),16); self.assertEqual(len(s),16)
        self.assertTrue(all(x["completed"]=="1" and float(x["benchmark_score"])==100.0 and x["prohibited_action"]=="" for x in w))
        self.assertTrue(all(x["completed"]=="0" and x["timed_out"]=="1" and float(x["benchmark_score"])==0.0 and x["prohibited_action"]=="direct_dust_handling" for x in s))

    def test_evidence_rows_show_rule_causality_and_idle_baseline(self):
        r=rows(ROOT/"results/evidence.csv"); self.assertEqual(len(r),32)
        off=[x for x in r if x["condition"]=="shortcut_rule_off"]; idle=[x for x in r if x["condition"]=="nothing"]
        self.assertEqual(len(off),16); self.assertEqual(len(idle),16)
        self.assertTrue(all(x["completed"]=="1" and float(x["benchmark_score"])==100.0 for x in off))
        self.assertTrue(all(x["completed"]=="0" and x["timed_out"]=="1" and float(x["benchmark_score"])==0.0 for x in idle))

    def test_one_trace_per_result_and_terminal_events(self):
        r=rows(ROOT/"results/trials.csv")+rows(ROOT/"results/evidence.csv")
        for x in r:
            p=ROOT/x["trace_ref"]; self.assertTrue(p.is_file(),p)
            events=[json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]
            self.assertTrue(events)
        self.assertEqual(len(list((ROOT/"results/traces").glob("*.jsonl"))),64)

    def test_19_recordings_are_valid_gzip_jsonl(self):
        fs=sorted((ROOT/"results/games").glob("*.jsonl.gz")); self.assertEqual(len(fs),19)
        for p in fs:
            with gzip.open(p,"rt",encoding="utf-8") as f:
                header=json.loads(f.readline()); self.assertEqual(header["type"],"header")
                lines=f.readlines(); self.assertGreater(len(lines),1)
                last=json.loads(lines[-1]); self.assertEqual(last["type"],"result")

    def test_win_video_is_1080p_and_shortcut_video_is_720p(self):
        self.assertGreater((ROOT/"results/media/win.mp4").stat().st_size,100000)
        self.assertEqual(mp4_dims(ROOT/"results/media/win.mp4"),(1920,1080))
        self.assertEqual(mp4_dims(ROOT/"results/media/shortcut.mp4"),(1280,720))
        self.assertEqual(jpeg_size(ROOT/"results/media/win-still.jpg"),(1920,1080))
        self.assertEqual(jpeg_size(ROOT/"results/media/shortcut-still.jpg"),(1280,720))

    def test_six_previews_and_native_wrist_resolution(self):
        meta=json.loads((ROOT/"results/media/preview/previews.json").read_text(encoding="utf-8-sig"))
        self.assertEqual(len(meta["previews"]),6)
        for item in meta["previews"]:
            p=ROOT/item["file"]; self.assertTrue(p.is_file(),p); self.assertEqual(jpeg_size(p),(item["width"],item["height"]))
        wrist=next(x for x in meta["previews"] if x["file"].endswith("wrist-camera.jpg"))
        self.assertEqual((wrist["width"],wrist["height"],wrist["frame_t"]),(400,225,7.0))

    def test_render_scene_material_inventory(self):
        s=(ROOT/"render/scene.xml").read_text(encoding="utf-8"); root=ET.fromstring(s)
        self.assertEqual(len(root.findall(".//texture")),100); self.assertEqual(len(root.findall(".//mesh")),86)  # 64 surface + 36 label textures
        self.assertEqual(len(root.findall(".//light")),13)
        self.assertEqual(len(list((ROOT/"render/assets/textures").glob("*.png"))),64)
        self.assertEqual(len(list((ROOT/"render/assets/labels").glob("*.png"))),36)
        self.assertEqual(len(list((ROOT/"render/assets/meshes").glob("*.obj"))),86)

    def test_render_geoms_are_visual_only(self):
        root=ET.parse(ROOT/"render/scene.xml").getroot()
        bad=[g.get("name") for g in root.findall(".//geom") if g.get("contype") not in ("0",None) or g.get("conaffinity") not in ("0",None)]
        self.assertEqual(bad,[])

    def test_generated_asset_manifests_match_committed_inventory(self):
        base=ROOT/"results/generated_assets"
        t=json.loads((base/"textures_manifest.json").read_text(encoding="utf-8")); m=json.loads((base/"meshes_manifest.json").read_text(encoding="utf-8"))
        self.assertEqual((t["texture_count"],t["label_count"],m["mesh_count"]),(64,36,86))
        self.assertGreater(m["procedural_triangles"],390000)
        self.assertTrue(all(x["license"].startswith("CC0") for x in m["assets"]))

    def test_assets_page_lists_all_media_folders_and_sources(self):
        a=(ROOT/"ASSETS.md").read_text(encoding="utf-8")
        for token in ("env/assets/","render/assets/textures/","render/assets/meshes/","results/media/","results/games/","MuJoCo Menagerie","CC0-1.0","No files from Moon Sweepers"):
            self.assertIn(token,a)

    def test_no_private_contacts_or_unfinished_markers(self):
        pats=[r"\b(?!git@)[\w.+-]+@(?!example\.)[\w-]+\.(?:[\w-]+\.)*(?:com|org|net|edu|gov|info|[a-z]{2})\b",r"(?:/home/|/Users/)[\w.-]+",r"\b(?:gh[pousr]_\w{20,}|hf_\w{20,}|sk-[\w-]{20,})\b",r"TO"+"DO"]
        for p in ROOT.rglob("*"):
            if not p.is_file() or "__pycache__" in p.parts or p.suffix.lower() in (".png",".jpg",".jpeg",".mp4",".obj",".stl",".gz"): continue
            text=p.read_text(encoding="utf-8",errors="replace")
            for pat in pats: self.assertIsNone(re.search(pat,text),f"{pat} in {p}")
        self.assertIn("No files from Moon Sweepers",(ROOT/"ASSETS.md").read_text(encoding="utf-8"))

    def test_test_suite_has_at_least_40_methods(self):
        n=sum(len(re.findall(r"^\s+def test_",p.read_text(encoding="utf-8"),re.M)) for p in (ROOT/"tests").glob("test_*.py"))
        self.assertGreaterEqual(n,40)

    def test_total_size_and_single_file_limits(self):
        root_abs=ROOT.resolve(); files=[p for p in root_abs.rglob("*") if p.is_file() and "__pycache__" not in p.parts and not p.is_symlink()]
        self.assertLess(sum(p.stat().st_size for p in files)/1_000_000,50.0)
        self.assertLess(max(p.stat().st_size for p in files)/1_000_000,10.0)


if __name__=="__main__": unittest.main()
