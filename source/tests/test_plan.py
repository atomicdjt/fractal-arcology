from dataclasses import replace
import unittest

from fractal_addon.config import Config, PRESETS, preset
from fractal_addon.plan import DECKS, build, validate


class PlanningTests(unittest.TestCase):
    def test_matrix(self):
        for name in PRESETS:
            for seed in (0,1,42,109,1776,2**31-1):
                with self.subTest(name=name,seed=seed):
                    config=preset(name,seed)
                    plan=build(config)
                    self.assertEqual(plan.fingerprint(),build(Config.decode(config.encode())).fingerprint())
                    self.assertEqual(validate(plan),[])

    def test_variation_changes_layout(self):
        a=build(preset("PRIME",22))
        b=build(preset("PRIME",23))
        self.assertNotEqual(a.towers,b.towers)
        self.assertNotEqual(a.links,b.links)

    def test_presets_change_rules(self):
        specs={(len(plan.towers),plan.towers[0].pitch,plan.towers[0].form)
               for name in PRESETS for plan in (build(preset(name)),)}
        self.assertEqual(len(specs),len(PRESETS))

    def test_boundaries(self):
        for name in PRESETS:
            for span,height,depth,districts in ((132,52,0,1),(320,220,3,6)):
                with self.subTest(name=name,span=span):
                    config=replace(preset(name),span=span,height=height,depth=depth,districts=districts,budget=40000)
                    plan=build(config)
                    self.assertLessEqual(max(t.top for t in plan.towers),height)
                    self.assertEqual(validate(plan),[])

    def test_native_geometry_budget_guard(self):
        with self.assertRaisesRegex(ValueError,"budget"):
            build(replace(Config(),budget=250))
        with self.assertRaisesRegex(ValueError,"span"):
            build(replace(Config(),span=0))

    def test_detects_missing_deck_and_bad_mount(self):
        p=build(Config())
        self.assertTrue(any("disconnected" in issue for issue in validate(replace(p,links=tuple(
            l for l in p.links if l.level==DECKS[0])))))
        self.assertTrue(any("attachment" in issue for issue in validate(replace(p,pods=(
            replace(p.pods[0],projection=100),)+p.pods[1:]))))
        self.assertTrue(any("orientation" in issue for issue in validate(replace(p,pods=(
            replace(p.pods[0],face=8),)+p.pods[1:]))))

    def test_serialization_rejects_unknown_schema_missing_and_nan(self):
        for payload in ('[]','{"schema":2,"settings":{}}','{"schema":1,"settings":{}}'):
            with self.assertRaises(ValueError):
                Config.decode(payload)
        with self.assertRaises(ValueError):
            replace(Config(),variation=float("nan")).encode()


if __name__=="__main__":
    unittest.main()
