import copy
import json
import unittest
from pathlib import Path

import generate_registry as gen

DATA = Path(__file__).resolve().parent.parent / "data" / "councils.json"


class TestGenerator(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = json.loads(DATA.read_text(encoding="utf-8"))

    def test_validate_accepts_real_data(self):
        gen.validate(self.doc)  # must not raise

    def test_validate_rejects_duplicate_id(self):
        bad = copy.deepcopy(self.doc)
        bad["entries"][1]["id"] = bad["entries"][0]["id"]
        with self.assertRaises(ValueError):
            gen.validate(bad)

    def test_validate_rejects_bad_communion(self):
        bad = copy.deepcopy(self.doc)
        bad["entries"][0]["recognized_as_ecumenical_by"] = ["catholic", "anglican"]
        with self.assertRaises(ValueError):
            gen.validate(bad)

    def test_validate_rejects_missing_catholic(self):
        bad = copy.deepcopy(self.doc)
        bad["entries"][0]["recognized_as_ecumenical_by"] = ["eastern_orthodox"]
        with self.assertRaises(ValueError):
            gen.validate(bad)

    def test_validate_rejects_wrong_count(self):
        bad = copy.deepcopy(self.doc)
        bad["entries"].pop()  # drop last entry, now len != 21
        with self.assertRaises(ValueError):
            gen.validate(bad)

    def test_validate_rejects_non_contiguous_numbers(self):
        bad = copy.deepcopy(self.doc)
        bad["entries"][5]["number"] = 99  # breaks contiguity
        with self.assertRaises(ValueError):
            gen.validate(bad)

    def test_validate_rejects_malformed_id(self):
        bad = copy.deepcopy(self.doc)
        bad["entries"][0]["id"] = "oec:trent"  # missing ordinal
        with self.assertRaises(ValueError):
            gen.validate(bad)

    def test_validate_rejects_empty_recognition_set(self):
        bad = copy.deepcopy(self.doc)
        bad["entries"][0]["recognized_as_ecumenical_by"] = []
        with self.assertRaises(ValueError):
            gen.validate(bad)

    def test_validate_rejects_malformed_rp_crossref(self):
        bad = copy.deepcopy(self.doc)
        bad["entries"][0]["reigning_pontiff"] = "paul-iii"  # missing rp: prefix
        with self.assertRaises(ValueError):
            gen.validate(bad)

    def test_validate_rejects_year_start_after_year_end(self):
        bad = copy.deepcopy(self.doc)
        bad["entries"][0]["year_start"] = 400
        bad["entries"][0]["year_end"] = 300
        with self.assertRaises(ValueError):
            gen.validate(bad)

    def test_validate_rejects_century_mismatch(self):
        bad = copy.deepcopy(self.doc)
        bad["entries"][0]["century"] = 99  # wrong century, years left valid
        with self.assertRaises(ValueError):
            gen.validate(bad)

    def test_validate_rejects_empty_significance(self):
        bad = copy.deepcopy(self.doc)
        bad["entries"][0]["significance"] = ""
        with self.assertRaises(ValueError):
            gen.validate(bad)

    def test_validate_rejects_missing_number_key(self):
        # A structurally incomplete entry must raise ValueError (the required-keys
        # guard), not KeyError from the contiguity check that dereferences "number".
        bad = copy.deepcopy(self.doc)
        del bad["entries"][0]["number"]
        with self.assertRaises(ValueError):
            gen.validate(bad)

    def test_validate_rejects_missing_name(self):
        # render() dereferences "name", so validate() must guard it.
        bad = copy.deepcopy(self.doc)
        del bad["entries"][0]["name"]
        with self.assertRaises(ValueError):
            gen.validate(bad)

    def test_validate_rejects_missing_location(self):
        # render() dereferences "location", so validate() must guard it.
        bad = copy.deepcopy(self.doc)
        del bad["entries"][0]["location"]
        with self.assertRaises(ValueError):
            gen.validate(bad)

    def test_validate_rejects_missing_convened_by_text(self):
        # render() dereferences convened_by["text"], so validate() must guard it.
        bad = copy.deepcopy(self.doc)
        del bad["entries"][0]["convened_by"]["text"]
        with self.assertRaises(ValueError):
            gen.validate(bad)

    def test_render_contains_all_ids_and_header(self):
        out = gen.render(self.doc)
        self.assertIn("# Ecumenical Councils", out)
        for e in self.doc["entries"]:
            self.assertIn(e["id"], out)

    def test_render_has_legend_for_communion_codes(self):
        out = gen.render(self.doc)
        for token in ["**C** =", "**EO** =", "**OO** =", "**CE** ="]:
            self.assertIn(token, out)

    def test_validate_rejects_empty_pontiffs(self):
        bad = copy.deepcopy(self.doc)
        bad["entries"][0]["pontiffs"] = []
        with self.assertRaises(ValueError):
            gen.validate(bad)

    def test_validate_rejects_pontiff_with_unknown_source(self):
        bad = copy.deepcopy(self.doc)
        bad["entries"][0]["pontiffs"][0]["source"] = "wikipedia"
        with self.assertRaises(ValueError):
            gen.validate(bad)

    def test_validate_rejects_pontiff_source_that_is_not_a_string(self):
        for value in ([], {}, ["lortz-1982"]):
            bad = copy.deepcopy(self.doc)
            bad["entries"][0]["pontiffs"][0]["source"] = value
            with self.subTest(value=value), self.assertRaises(ValueError):
                gen.validate(bad)

    def test_validate_rejects_pontiff_without_locator(self):
        bad = copy.deepcopy(self.doc)
        bad["entries"][0]["pontiffs"][0]["locator"] = " "
        with self.assertRaises(ValueError):
            gen.validate(bad)

    def test_validate_rejects_pontiff_listed_twice(self):
        bad = copy.deepcopy(self.doc)
        p = bad["entries"][15]["pontiffs"]
        p.append(copy.deepcopy(p[0]))
        with self.assertRaises(ValueError):
            gen.validate(bad)

    def test_validate_rejects_reigning_pontiff_not_among_pontiffs(self):
        bad = copy.deepcopy(self.doc)
        bad["entries"][0]["reigning_pontiff"] = "rp:damasus-i"
        with self.assertRaises(ValueError):
            gen.validate(bad)

    def test_validate_rejects_incomplete_printed_source(self):
        for field in ("citation", "locator"):
            for value in (None, " "):
                bad = copy.deepcopy(self.doc)
                src = bad["sources"]["printed"][0]
                if value is None:
                    del src[field]
                else:
                    src[field] = value
                with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                    gen.validate(bad)

    def test_validate_rejects_duplicate_printed_source(self):
        bad = copy.deepcopy(self.doc)
        bad["sources"]["printed"].append(copy.deepcopy(bad["sources"]["printed"][0]))
        with self.assertRaises(ValueError):
            gen.validate(bad)

    def test_render_lists_the_printed_sources(self):
        out = gen.render(self.doc)
        for p in self.doc["sources"]["printed"]:
            self.assertIn(f"`{p['key']}`", out)


if __name__ == "__main__":
    unittest.main()
