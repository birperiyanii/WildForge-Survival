"""v1.0.0.3.8 Yeni Tarz yapılar: Klasik çizimin şekli korunur, bitkilerle aynı yeni tarza çevrilir.
Yan yana döşenen parçalar (duvar, zemin, ray, tarla, halı, çit) dikişsiz kalsın diye çizgisiz ve düz ışıkla."""
import os, re, sys
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from restyle import restyle  # noqa: E402

KINDS = ("alchemy anvil aquarium armor_bench bear_trap bed bedroll boat camp_flag campfire chair chest cooking_pot "
         "crystal_table dig_site display_case display_shelf elevator ember_grill farmland feeder flower_pot furnace "
         "jewelry lamp leather_bench loom mech_door mechanic minecart oven painting pedestal pet_bed pressure_plate "
         "raft rail rail_stop rug shelf spike_trap stonecutter stove table tent tnt v_banner v_barn v_board v_brazier "
         "v_crop v_fence v_glowtotem v_oasis_well v_stall v_totem v_tower v_well water_trough weapon_bench wood_door "
         "wood_fence wood_floor wood_roof workbench ancient_pillar ruin_statue old_chest supply_crate fire_shrine "
         "golem_altar spider_nest cave_hole cave_up fallen_log mine_support staff_bench element_altar arcane_desk "
         "wall_cap_h wall_cap_v wall_face wall_h wall_post wall_v").split()
TILE = re.compile(r"^(wall_|wood_floor|rail(?!_stop)|farmland|rug|wood_fence|v_fence|wood_roof|wood_door|mech_door)")


def files(src):
    out = []
    for fn in sorted(os.listdir(src)):
        if not fn.endswith(".png"):
            continue
        b = fn[:-4]
        for k in KINDS:
            if b == k or re.match(re.escape(k) + r"(_[a-z0-9]+|__[a-z]+)+$", b):
                out.append(b)
                break
    return out


if __name__ == "__main__":
    src, dst = sys.argv[1], sys.argv[2]
    os.makedirs(dst, exist_ok=True)
    for b in files(src):
        t = bool(TILE.match(b))
        restyle(Image.open(os.path.join(src, b + ".png")), outline=not t, tile=t).save(os.path.join(dst, b + ".png"))
    print(len(files(src)))
