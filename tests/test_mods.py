import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from game.game_state import Game
from game.mods import (ModError, ModStore, fetch_catalog, recipes_for_world,
                       example_mods, validate_catalog, validate_manifest, validate_world_mods)
from game.recipes import RECIPE_BY_ID


def manifest(mod_id="forest_recipes", local_id="rope_from_vines"):
    return {"id": mod_id, "name": "Orman Tarifleri", "version": "1.0.0", "game_api": 1,
            "description": "Mevcut eşyalar için yeni tarifler.",
            "recipes": [{"id": local_id, "out": "rope", "n": 2,
                         "needs": {"fiber": 2, "wood": 1}, "station": None, "time": 1.0}]}


class ModManifestTests(unittest.TestCase):
    def test_manifest_normalizes_recipe_and_namespaces_per_world(self):
        safe = validate_manifest(manifest())
        self.assertEqual(safe["recipes"][0]["id"], "rope_from_vines")
        world_recipes = recipes_for_world({safe["id"]: safe})
        self.assertEqual(world_recipes[0]["id"], "forest_recipes:rope_from_vines")
        self.assertEqual(world_recipes[0]["out"], "rope")

    def test_code_and_unknown_items_are_rejected(self):
        bad = manifest()
        bad["python"] = "print('no')"
        with self.assertRaises(ModError):
            validate_manifest(bad)
        bad = manifest()
        bad["assets"] = {"path": "items/icon.png"}
        bad["items"] = [{"id": "icon_item", "name": "Simge", "icon": "items/icon.png"}]
        with self.assertRaises(ModError):
            validate_manifest(bad)
        bad = manifest()
        bad["recipes"][0]["out"] = "not_an_item"
        with self.assertRaises(ModError):
            validate_manifest(bad)

    def test_incompatible_api_and_duplicate_recipe_are_rejected(self):
        bad = manifest()
        bad["game_api"] = 99
        with self.assertRaises(ModError):
            validate_manifest(bad)
        bad = manifest()
        bad["recipes"].append(dict(bad["recipes"][0]))
        with self.assertRaises(ModError):
            validate_manifest(bad)

    def test_catalog_checks_schema_and_duplicate_mod_ids(self):
        self.assertEqual(len(validate_catalog({"schema": 1, "mods": [manifest()]})), 1)
        with self.assertRaises(ModError):
            validate_catalog({"schema": 1, "mods": [manifest(), manifest()]})
        with self.assertRaises(ModError):
            validate_catalog({"schema": 2, "mods": []})

    def test_world_mod_manifest_key_must_match(self):
        with self.assertRaises(ModError):
            validate_world_mods({"other_id": manifest()})
        with self.assertRaises(ModError):
            fetch_catalog("http://example.invalid/catalog.json")


class ModStoreTests(unittest.TestCase):
    def test_install_enable_disable_and_remove(self):
        with tempfile.TemporaryDirectory() as folder:
            store = ModStore(folder)
            store.install(manifest())
            store.set_enabled("forest_recipes", True)
            pinned = store.enabled_manifests()
            self.assertIn("forest_recipes", pinned)
            store.set_enabled("forest_recipes", False)
            self.assertEqual(store.enabled_manifests(), {})
            self.assertIn("forest_recipes", pinned)  # World snapshot is independent of manager state.
            self.assertTrue(store.remove("forest_recipes"))
            self.assertEqual(store.installed(), [])

    def test_source_urls_must_be_https(self):
        with tempfile.TemporaryDirectory() as folder:
            store = ModStore(folder)
            with self.assertRaises(ModError):
                store.add_source("http://example.invalid/catalog.json")
            self.assertTrue(store.add_source("https://example.invalid/catalog.json"))
            self.assertFalse(store.add_source("https://example.invalid/catalog.json"))

    def test_three_example_mods_toggle_and_apply_to_new_world(self):
        with tempfile.TemporaryDirectory() as folder:
            store = ModStore(folder)
            examples = [validate_manifest(m) for m in example_mods()]
            self.assertEqual(len(examples), 3)
            for mod in examples:
                store.install(mod)
            for mod in examples:
                store.set_enabled(mod["id"], True)

            snapshot = store.enabled_manifests()
            game = Game(seed=44, mode="creative", mods=snapshot)
            expected = {
                "wf_forager_trial:sun_berry_mix": "wf_forager_trial:sun_berry",
                "wf_flint_trial:stone_to_flint": "wf_flint_trial:flint",
                "wf_flint_trial:flint_torch": "torch",
                "wf_trail_food_trial:trail_ration": "wf_trail_food_trial:trail_ration",
            }
            for recipe_id, output in expected.items():
                self.assertEqual(game.recipe_by_id[recipe_id]["out"], output)
                self.assertTrue(game.craft(recipe_id))
            for _ in range(4):
                game.update_crafting(10)
            self.assertEqual(game.inventory.count("wf_forager_trial:sun_berry"), 1)
            self.assertEqual(game.inventory.count("wf_flint_trial:flint"), 1)
            self.assertEqual(game.inventory.count("torch"), 2)
            self.assertEqual(game.inventory.count("wf_trail_food_trial:trail_ration"), 1)

            store.set_enabled("wf_forager_trial", False)
            self.assertNotIn("wf_forager_trial", store.enabled_manifests())
            self.assertIn("wf_forager_trial", game.mods)  # Existing world is a stable snapshot.
            next_game = Game(seed=45, mode="creative", mods=store.enabled_manifests())
            self.assertNotIn("wf_forager_trial:sun_berry_mix", next_game.recipe_by_id)
            self.assertIn("wf_flint_trial:flint_torch", next_game.recipe_by_id)


class WorldIsolationTests(unittest.TestCase):
    def test_mods_are_world_local_saved_and_not_added_to_global_recipes(self):
        safe = validate_manifest(manifest())
        recipe_id = "forest_recipes:rope_from_vines"
        modded = Game(seed=31, mode="peaceful", mods={safe["id"]: safe})
        normal = Game(seed=31, mode="peaceful")
        self.assertIn(recipe_id, modded.recipe_by_id)
        self.assertNotIn(recipe_id, normal.recipe_by_id)
        self.assertNotIn(recipe_id, RECIPE_BY_ID)
        modded.inventory.add("fiber", 2)
        modded.inventory.add("wood", 1)
        self.assertTrue(modded.craft(recipe_id))
        restored = Game.from_save(modded.to_save())
        self.assertIn(recipe_id, restored.recipe_by_id)
        self.assertEqual(restored.mods["forest_recipes"]["version"], "1.0.0")
        self.assertEqual(restored.craft_queue[0][0], recipe_id)
        restored.update_crafting(2)
        self.assertEqual(restored.inventory.count("rope"), 2)


if __name__ == "__main__":
    unittest.main()
