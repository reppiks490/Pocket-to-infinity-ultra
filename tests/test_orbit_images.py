"""Composed PNG quickstarts, bounded output contracts and missing Pillow."""
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from orbit import recipes
from orbit.catalog import Catalog, image_runtime_available
from orbit.flow import Runner
from ultra.common import Refusal


def pixels(encoded):
    raw=base64.b64decode(encoded,validate=True)
    if len(raw)<33 or raw[:8]!=b"\x89PNG\r\n\x1a\n" or raw[12:16]!=b"IHDR":
        raise AssertionError("bad PNG structure")
    width,height=int.from_bytes(raw[16:20],"big"),int.from_bytes(raw[20:24],"big")
    return (width,height),hashlib.sha256(raw).hexdigest()


class ImageComposition(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog=Catalog()

    def setUp(self):
        self.runner=Runner(self.catalog)

    def test_checked_contact_sheet_and_histogram_recipe(self):
        flow=json.loads((ROOT/"examples/orbit-image.json").read_text())
        plan=self.runner.plan(flow)
        self.assertEqual([x["route"] for x in plan["steps"]],
                         ["image.png_contact_sheet","image.png_palette_histogram"])
        result=self.runner.run(flow,plan["plan_sha256"],"png-contact")
        self.assertEqual(result["status"],"EXECUTED")
        sheet=result["result"]["contact_sheet"]
        palette=result["result"]["palette"]
        size,raw_hash=pixels(sheet["png_base64"])
        self.assertEqual(size,(6,6))
        self.assertEqual(raw_hash,sheet["png_sha256"])
        self.assertEqual(palette["pixels"],36)
        self.assertEqual(sum(c["count"] for c in palette["colors"])+palette["other_pixels"],36)
        self.assertEqual(palette["input_sha256"],sheet["png_sha256"])
        self.assertEqual(self.runner.run(flow,plan["plan_sha256"],"png-contact")["replayed"],True)

    def test_nearest_resize_preserves_exact_palette(self):
        example=self.catalog.examples["image.png_resize_nearest"]
        source_size,_=pixels(example["png_base64"])
        source_palette=self.catalog.execute("image.png_palette_histogram",dict(png_base64=example["png_base64"],limit=16))
        flow=recipes.prepare("png_resize_review",dict(png_base64=example["png_base64"],
            width=source_size[0]*2,height=source_size[1]*2,palette_limit=16))
        result=self.runner.run(flow,self.runner.plan(flow)["plan_sha256"],"png-resize")
        self.assertEqual(result["status"],"EXECUTED")
        rendered=result["result"]["resized"]
        size,digest=pixels(rendered["png_base64"])
        self.assertEqual(size,(source_size[0]*2,source_size[1]*2))
        self.assertEqual(digest,rendered["png_sha256"])
        self.assertEqual(result["result"]["palette"]["input_sha256"],digest)
        actual_palette=result["result"]["palette"]
        expected_counts={tuple(row["rgba"]):row["count"]*4 for row in source_palette["colors"]}
        actual_counts={tuple(row["rgba"]):row["count"] for row in actual_palette["colors"]}
        self.assertEqual(actual_counts,expected_counts)
        self.assertEqual(actual_palette["pixels"],source_palette["pixels"]*4)

    def test_bad_png_fails_without_a_partial_artifact(self):
        flow=json.loads((ROOT/"examples/orbit-image.json").read_text())
        flow["inputs"]["images"][0]="this-is-not-a-png"
        plan=self.runner.plan(flow)
        result=self.runner.run(flow,plan["plan_sha256"],"bad-png")
        self.assertEqual(result["status"],"STEP_REFUSED")
        self.assertNotIn("result",result)
        self.assertEqual(result["failed_step"],"sheet")

    def test_recipe_rejects_invalid_grid_and_extra_fields(self):
        flow=json.loads((ROOT/"examples/orbit-image.json").read_text())
        inputs=flow["inputs"]
        with self.assertRaises(Refusal):
            recipes.prepare("png_contact_review",dict(inputs,images=inputs["images"][:1]))
        with self.assertRaises(Refusal):
            recipes.prepare("png_resize_review",dict(png_base64="x",width=513,height=1,palette_limit=1))
        with self.assertRaises(Refusal):
            recipes.prepare("png_resize_review",dict(png_base64="x",width=1,height=1,palette_limit=1,extra=True))

    def test_output_contracts_connect_by_type(self):
        source=self.catalog.entries["image.png_contact_sheet"]["outputs"]
        target=self.catalog.schemas["image.png_palette_histogram"]["properties"]["png_base64"]
        self.assertEqual(source["png_base64"],"string")
        self.assertEqual(target["type"],"string")
        self.assertEqual(self.catalog.entries["image.png_contact_sheet"]["outputs"]["width"],"integer")
        for name in ("image.png_crop","image.png_resize_nearest","image.png_pad",
                     "image.png_alpha_composite","image.png_contact_sheet",
                     "image.png_palette_histogram"):
            self.assertEqual(set(self.catalog.samples[name]),set(self.catalog.entries[name]["outputs"]),name)


class MissingImageProvider(unittest.TestCase):
    def test_probe_matches_the_isolated_worker_interpreter(self):
        with patch("orbit.catalog.find_spec",return_value=None), \
             patch("orbit.catalog.subprocess.run",return_value=subprocess.CompletedProcess([],0)) as run:
            self.assertTrue(image_runtime_available())
        command=run.call_args.args[0]
        self.assertEqual(command,[sys.executable,"-I","-B","-c","import PIL"])

    def test_missing_pillow_gracefully_disables_only_image_routes(self):
        with patch("orbit.catalog.image_runtime_available",return_value=False):
            catalog=Catalog()
        image=[n for n in catalog.entries if n.startswith("image.png_")]
        self.assertEqual(len(image),6)
        self.assertTrue(all(not catalog.entries[n]["available"] for n in image))
        self.assertTrue(catalog.entries["measure.convert"]["available"])


if __name__=="__main__":
    unittest.main()
