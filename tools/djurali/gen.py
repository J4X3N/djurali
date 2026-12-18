import re, sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from dexdata import FAMILIES

PEX = sys.argv[1]
OUT = sys.argv[2]
os.makedirs(OUT, exist_ok=True)

# ---------- move pools: (physical list, special list), weakest first ----------
POOLS = {
 "NORMAL":   (["TACKLE","QUICK_ATTACK","HEADBUTT","TAKE_DOWN","SLAM","BODY_SLAM","DOUBLE_EDGE","GIGA_IMPACT"],
              ["TACKLE","SWIFT","ROUND","UPROAR","HYPER_VOICE","BOOMBURST","HYPER_BEAM","HYPER_BEAM"]),
 "DARK":     (["BITE","FEINT_ATTACK","ASSURANCE","SUCKER_PUNCH","CRUNCH","NIGHT_SLASH","KNOCK_OFF","FOUL_PLAY"],
              ["SNARL","FEINT_ATTACK","SNARL","NASTY_PLOT","DARK_PULSE","DARK_PULSE","FIERY_WRATH","DARK_PULSE"]),
 "GHOST":    (["ASTONISH","LICK","SHADOW_SNEAK","SHADOW_CLAW","SHADOW_CLAW","PHANTOM_FORCE","POLTERGEIST","POLTERGEIST"],
              ["ASTONISH","NIGHT_SHADE","HEX","HEX","SHADOW_BALL","SHADOW_BALL","SHADOW_BALL","SHADOW_BALL"]),
 "GROUND":   (["MUD_SLAP","SAND_ATTACK","BULLDOZE","DIG","STOMPING_TANTRUM","HIGH_HORSEPOWER","EARTHQUAKE","HEADLONG_RUSH"],
              ["MUD_SLAP","SAND_ATTACK","MUD_SHOT","MUD_BOMB","SCORCHING_SANDS","EARTH_POWER","EARTH_POWER","EARTH_POWER"]),
 "STEEL":    (["METAL_CLAW","IRON_DEFENSE","BULLET_PUNCH","IRON_HEAD","IRON_TAIL","HEAVY_SLAM","GYRO_BALL","IRON_HEAD"],
              ["METAL_SOUND","MIRROR_SHOT","IRON_DEFENSE","FLASH_CANNON","FLASH_CANNON","STEEL_BEAM","FLASH_CANNON","STEEL_BEAM"]),
 "WATER":    (["WATER_GUN","AQUA_JET","WATER_PULSE","AQUA_TAIL","RAZOR_SHELL","WATERFALL","LIQUIDATION","WAVE_CRASH"],
              ["WATER_GUN","BUBBLE","BUBBLE_BEAM","WATER_PULSE","SCALD","SURF","HYDRO_PUMP","HYDRO_PUMP"]),
 "ICE":      (["POWDER_SNOW","ICE_SHARD","ICE_FANG","AVALANCHE","ICICLE_CRASH","ICICLE_CRASH","ICE_SPINNER","ICICLE_CRASH"],
              ["POWDER_SNOW","ICY_WIND","FROST_BREATH","AURORA_BEAM","ICE_BEAM","ICE_BEAM","BLIZZARD","BLIZZARD"]),
 "FLYING":   (["PECK","WING_ATTACK","PLUCK","AERIAL_ACE","DRILL_PECK","DUAL_WINGBEAT","BRAVE_BIRD","BRAVE_BIRD"],
              ["GUST","AIR_CUTTER","TAILWIND","AIR_SLASH","AIR_SLASH","ROOST","HURRICANE","HURRICANE"]),
 "ELECTRIC": (["THUNDER_SHOCK","NUZZLE","SPARK","THUNDER_FANG","THUNDER_PUNCH","WILD_CHARGE","VOLT_TACKLE","WILD_CHARGE"],
              ["THUNDER_SHOCK","THUNDER_WAVE","SHOCK_WAVE","ELECTRO_BALL","DISCHARGE","THUNDERBOLT","THUNDER","THUNDER"]),
 "BUG":      (["STRING_SHOT","BUG_BITE","FURY_CUTTER","U_TURN","X_SCISSOR","LUNGE","MEGAHORN","FIRST_IMPRESSION"],
              ["STRING_SHOT","STRUGGLE_BUG","SILVER_WIND","SIGNAL_BEAM","BUG_BUZZ","QUIVER_DANCE","BUG_BUZZ","BUG_BUZZ"]),
 "PSYCHIC":  (["CONFUSION","PSYCHO_CUT","ZEN_HEADBUTT","PSYCHO_CUT","ZEN_HEADBUTT","PSYCHIC_FANGS","ZEN_HEADBUTT","PSYCHIC_FANGS"],
              ["CONFUSION","PSYBEAM","CALM_MIND","PSYSHOCK","PSYCHIC","FUTURE_SIGHT","PSYCHIC","EXPANDING_FORCE"]),
 "FIGHTING": (["LOW_KICK","ROCK_SMASH","DOUBLE_KICK","BRICK_BREAK","BULK_UP","DRAIN_PUNCH","HIGH_JUMP_KICK","CLOSE_COMBAT"],
              ["LOW_KICK","VACUUM_WAVE","FORCE_PALM","AURA_SPHERE","AURA_SPHERE","FOCUS_BLAST","FOCUS_BLAST","FOCUS_BLAST"]),
 "POISON":   (["POISON_STING","POISON_FANG","POISON_TAIL","VENOSHOCK","POISON_JAB","TOXIC","GUNK_SHOT","GUNK_SHOT"],
              ["POISON_STING","SMOG","ACID","VENOSHOCK","SLUDGE_BOMB","TOXIC","SLUDGE_WAVE","SLUDGE_BOMB"]),
 "DRAGON":   (["DRAGON_BREATH","TWISTER","DRAGON_TAIL","DRAGON_CLAW","DRAGON_DANCE","DRAGON_RUSH","OUTRAGE","OUTRAGE"],
              ["DRAGON_BREATH","TWISTER","DRAGON_PULSE","DRAGON_PULSE","DRAGON_PULSE","DRACO_METEOR","DRACO_METEOR","DRACO_METEOR"]),
 "FIRE":     (["EMBER","FLAME_WHEEL","FIRE_FANG","FIRE_LASH","FIRE_PUNCH","FLARE_BLITZ","FLARE_BLITZ","FLARE_BLITZ"],
              ["EMBER","FIRE_SPIN","INCINERATE","FLAME_BURST","FLAMETHROWER","HEAT_WAVE","FIRE_BLAST","FIRE_BLAST"]),
 "GRASS":    (["ABSORB","VINE_WHIP","RAZOR_LEAF","BULLET_SEED","SEED_BOMB","LEAF_BLADE","WOOD_HAMMER","POWER_WHIP"],
              ["ABSORB","MEGA_DRAIN","MAGICAL_LEAF","GIGA_DRAIN","ENERGY_BALL","ENERGY_BALL","LEAF_STORM","LEAF_STORM"]),
 "ROCK":     (["ROCK_THROW","ROCK_TOMB","SMACK_DOWN","ROCK_BLAST","ROCK_SLIDE","STONE_EDGE","HEAD_SMASH","STONE_EDGE"],
              ["ROCK_THROW","ROCK_TOMB","ANCIENT_POWER","POWER_GEM","POWER_GEM","METEOR_BEAM","POWER_GEM","METEOR_BEAM"]),
 "FAIRY":    (["FAIRY_WIND","CHARM","DRAINING_KISS","PLAY_ROUGH","PLAY_ROUGH","PLAY_ROUGH","SPIRIT_BREAK","PLAY_ROUGH"],
              ["FAIRY_WIND","DISARMING_VOICE","DRAINING_KISS","DAZZLING_GLEAM","DAZZLING_GLEAM","MOONBLAST","MOONBLAST","MOONBLAST"]),
}
STATUS_FILLERS = ["GROWL","LEER","PROTECT","REST","SUBSTITUTE"]

def learnset_for(family):
    final = family["stages"][-1]
    t1 = final["types"][0]
    t2 = final["types"][1] if len(final["types"]) > 1 else "NORMAL"
    first = family["stages"][0]["types"][0]
    hp, atk, de, spe, spa, spd = final["stats"]
    idx = 0 if atk >= spa else 1
    p1 = POOLS[t1][idx]; p2 = POOLS[t2][idx]
    pfirst = POOLS[first][idx]
    moves = [(1, pfirst[0] if first != "NORMAL" else "TACKLE"), (1, "GROWL" if atk < spa else "LEER")]
    if first != "NORMAL":
        moves.insert(0, (1, "TACKLE"))
    levels = [5, 9, 13, 17, 21, 25, 29, 33, 37, 41, 45, 49, 53, 57]
    seen = {m for _, m in moves}
    a = b = 1
    for i, lv in enumerate(levels):
        pool, k = (p1, a) if i % 2 == 0 else (p2, b)
        while k < len(pool) and pool[k] in seen:
            k += 1
        if k >= len(pool):
            continue
        mv = pool[k]
        if i % 2 == 0: a = k + 1
        else: b = k + 1
        moves.append((lv, mv)); seen.add(mv)
    # legendary gets a signature-ish late set
    if family.get("legendary"):
        moves += [(60, "RAIN_DANCE"), (70, "ORIGIN_PULSE"), (80, "HYDRO_PUMP")]
    out = []
    for lv, mv in moves:
        if mv in seen or lv == 1:
            out.append((lv, mv))
    # de-dup preserve
    res, s = [], set()
    for lv, mv in out:
        if mv not in s:
            res.append((lv, mv)); s.add(mv)
    return res

def camel(key):
    return key.capitalize()

# ---------- verify constants exist ----------
moves_h = open(f"{PEX}/include/constants/moves.h").read()
abil_h = open(f"{PEX}/include/constants/abilities.h").read()
missing = set()
def chk(prefix, name, text):
    if not re.search(rf"\b{prefix}{name}\b", text):
        missing.add(prefix + name)

# ---------- placeholder graphic blocks ----------
fam_text = ""
for g in range(1, 10):
    fam_text += open(f"{PEX}/src/data/pokemon/species_info/gen_{g}_families.h").read()

def placeholder_block(sp):
    m = re.search(rf"\[SPECIES_{sp}\]\s*=\s*\n\s*\{{(.*?)\n    \}},", fam_text, re.S)
    if not m:
        raise SystemExit(f"placeholder not found {sp}")
    body = m.group(1)
    cry = re.search(r"\.cryId\s*=\s*(CRY_\w+)", body).group(1)
    start = body.index(".frontPic")
    # end at OVERWORLD(...) close, else at FOOTPRINT line
    ow = body.find("OVERWORLD(", start)
    if ow != -1:
        end = body.index("\n        )", ow) + len("\n        )")
    else:
        fp = body.index("FOOTPRINT(", start)
        end = body.index("\n", fp)
    blk = body[start:end]
    # strip leading indentation-correct
    blk = "        " + blk.lstrip()
    if blk.count("#if") != blk.count("#endif"):
        raise SystemExit(f"unbalanced #if in {sp}")
    scale = re.search(r"\.pokemonScale = (\d+),\s*\n\s*\.pokemonOffset = (-?\d+),\s*\n\s*\.trainerScale = (\d+),\s*\n\s*\.trainerOffset = (-?\d+),", body)
    return cry, blk, scale.groups() if scale else ("256","0","256","0")

# ---------- build ----------
species_enum, natdex_enum, dex_macro = [], [], []
info, learn, md = [], [], []
all_species = []
for fam in FAMILIES:
    ls = learnset_for(fam)
    fam["_ls"] = ls
    for st in fam["stages"]:
        all_species.append((fam, st))

def bst(s): return sum(s["stats"])

problems = []
for fam, st in all_species:
    k = st["key"]
    if len(st["name"]) > 12: problems.append(f"name too long {k}")
    if len(st["cat"]) > 12: problems.append(f"category too long {k}: {st['cat']}")
    for line in st["desc"].split("\n"):
        if len(line) > 42: problems.append(f"desc line too long {k}: {line}")
    if len(st["desc"].split("\n")) > 4: problems.append(f"desc >4 lines {k}")
    for a in st["abil"]:
        if a != "NONE": chk("ABILITY_", a, abil_h)
for fam in FAMILIES:
    for lv, mv in fam["_ls"]:
        chk("MOVE_", mv, moves_h)

if missing or problems:
    print("MISSING:", sorted(missing)); print("PROBLEMS:", problems); sys.exit(1)

for fam, st in all_species:
    k = st["key"]; c = camel(k)
    species_enum.append(f"    SPECIES_{k},")
    natdex_enum.append(f"    NATIONAL_DEX_{k},")
    dex_macro.append(f"    F({k}) \\")

# learnsets (one per family, shared by every stage)
learn.append("// Djurali level-up learnsets. Generated by tools/djurali/gen.py — edit dexdata.py and regenerate.\n")
for fam in FAMILIES:
    base = camel(fam["stages"][0]["key"])
    learn.append(f"static const struct LevelUpMove s{base}FamilyLevelUpLearnset[] = {{")
    for lv, mv in fam["_ls"]:
        learn.append(f"    LEVEL_UP_MOVE({lv:2d}, MOVE_{mv}),")
    learn.append("    LEVEL_UP_END\n};\n")

SPRITES = json.load(open(f"{PEX}/tools/djurali/sprites.json")) if os.path.exists(f"{PEX}/tools/djurali/sprites.json") else {}
gfx_decl = []
info.append("// Djurali species. Generated by tools/djurali/gen.py — edit dexdata.py and regenerate.")
info.append("// GRAPHICS AND CRIES ARE PLACEHOLDERS borrowed from existing Pokémon until custom sprites exist.\n")
EV_ORDER = ["HP","Attack","Defense","Speed","SpAttack","SpDefense"]
for fam in FAMILIES:
    base = camel(fam["stages"][0]["key"])
    n = len(fam["stages"])
    for i, st in enumerate(fam["stages"]):
        k = st["key"]
        hp, atk, de, spe, spa, spd = st["stats"]
        types = ", ".join("TYPE_" + t for t in st["types"])
        ab = ", ".join("ABILITY_" + a for a in st["abil"])
        total = bst(st)
        exp = round(total * (0.2 if i == 0 else 0.3 if i < n - 1 else 0.45)) if not fam.get("legendary") else 300
        evstat = EV_ORDER[max(range(6), key=lambda j: st["stats"][j])]
        evn = 1 if i == 0 else 2 if i < n - 1 else 3
        pseudo = fam.get("pseudo"); legend = fam.get("legendary")
        catch = 3 if legend else 45 if pseudo else (255 if i == 0 and n == 3 else 190 if i == 0 else 120 if i < n-1 else 75)
        growth = "GROWTH_SLOW" if (pseudo or legend) else "GROWTH_MEDIUM_FAST"
        eggs = "MON_EGG_GROUPS(EGG_GROUP_NO_EGGS_DISCOVERED)" if legend else "MON_EGG_GROUPS(EGG_GROUP_FIELD)"
        gender = "MON_GENDERLESS" if legend else "PERCENT_FEMALE(50)"
        cry, gfx, (ps, po, ts, to) = placeholder_block(st["ph"])
        desc = "\n".join(f'            "{l}\\n"' if j < len(st["desc"].split("\n")) - 1 else f'            "{l}"'
                         for j, l in enumerate(st["desc"].split("\n")))
        info.append(f"    [SPECIES_{k}] =\n    {{")
        info.append(f"        .baseHP        = {hp},\n        .baseAttack    = {atk},\n        .baseDefense   = {de},\n        .baseSpeed     = {spe},\n        .baseSpAttack  = {spa},\n        .baseSpDefense = {spd},")
        info.append(f"        .types = MON_TYPES({types}),")
        info.append(f"        .catchRate = {catch},\n        .expYield = {exp},\n        .evYield_{evstat} = {evn},")
        info.append(f"        .genderRatio = {gender},\n        .eggCycles = {120 if legend else 40 if pseudo else 20},\n        .friendship = {0 if legend else 70},")
        info.append(f"        .growthRate = {growth},\n        .eggGroups = {eggs},")
        info.append(f"        .abilities = {{ {ab} }},\n        .bodyColor = BODY_COLOR_{st['color']},")
        info.append(f"        .speciesName = _(\"{st['name']}\"),\n        .cryId = {cry}, // PLACEHOLDER cry\n        .natDexNum = NATIONAL_DEX_{k},")
        info.append(f"        .categoryName = _(\"{st['cat']}\"),\n        .height = {st['h']},\n        .weight = {st['w']},")
        info.append(f"        .description = COMPOUND_STRING(\n{desc}),")
        info.append(f"        .pokemonScale = {ps},\n        .pokemonOffset = {po},\n        .trainerScale = {ts},\n        .trainerOffset = {to},")
        folder = k.lower()
        if folder in SPRITES:
            sm = SPRITES[folder]; c = camel(k)
            shadow = re.search(r"\n\s*(SHADOW\(.*?\))", gfx)
            ow = re.search(r"\n(\s*OVERWORLD\(.*?\n        \))", gfx, re.S)
            lines = [
                f"        .frontPic = gMonFrontPic_{c},",
                f"        .frontPicSize = MON_COORDS_SIZE({sm['frontSize'][0]}, {sm['frontSize'][1]}),",
                "        .frontPicYOffset = 0,",
                "        .frontAnimFrames = ANIM_FRAMES(\n            ANIMCMD_FRAME(0, 15),\n            ANIMCMD_FRAME(1, 15),\n            ANIMCMD_FRAME(0, 15),\n        ),",
                "        .frontAnimId = ANIM_V_SQUISH_AND_BOUNCE,",
            ]
            if sm.get("float"):
                lines.append("        .enemyMonElevation = 8,")
            lines += [
                f"        .backPic = gMonBackPic_{c},",
                f"        .backPicSize = MON_COORDS_SIZE({sm['backSize'][0]}, {sm['backSize'][1]}),",
                "        .backPicYOffset = 6,",
                "        .backAnimId = BACK_ANIM_CONCAVE_ARC_SMALL,",
                f"        .palette = gMonPalette_{c},",
                f"        .shinyPalette = gMonShinyPalette_{c},",
                f"        .iconSprite = gMonIcon_{c},",
                f"        .iconPalIndex = {sm['iconPal']},",
                "        .pokemonJumpType = PKMN_JUMP_TYPE_NORMAL,",
                "        " + (shadow.group(1) if shadow else "SHADOW(0, 2, SHADOW_SIZE_M)"),
                f"        FOOTPRINT({c})",
            ]
            info.append("        // Custom Djurali sprites (graphics/pokemon/" + folder + ")")
            info.append("\n".join(lines))
            if ow:
                info.append("        // PLACEHOLDER overworld (follower) sprite: borrowed from SPECIES_" + st['ph'])
                info.append(ow.group(1))
            gfx_decl.append(f"""    const u32 gMonFrontPic_{c}[] = INCGFX_U32("graphics/pokemon/{folder}/anim_front.png", ".4bpp.smol");
    const u16 gMonPalette_{c}[] = INCGFX_U16("graphics/pokemon/{folder}/normal.pal", ".gbapal");
    const u32 gMonBackPic_{c}[] = INCGFX_U32("graphics/pokemon/{folder}/back.png", ".4bpp.smol");
    const u16 gMonShinyPalette_{c}[] = INCGFX_U16("graphics/pokemon/{folder}/shiny.pal", ".gbapal");
    const u8 gMonIcon_{c}[] = INCGFX_U8("graphics/pokemon/{folder}/icon.png", ".4bpp.rlfast");
#if P_FOOTPRINTS
    const u8 gMonFootprint_{c}[] = INCGFX_U8("graphics/pokemon/{folder}/footprint.png", ".1bpp");
#endif //P_FOOTPRINTS
""")
        else:
            info.append(f"        // PLACEHOLDER graphics: borrowed from SPECIES_{st['ph']}")
            info.append(gfx)
        if legend:
            info.append("        .isRestrictedLegendary = TRUE,")
        info.append(f"        .levelUpLearnset = s{base}FamilyLevelUpLearnset,")
        info.append(f"        .teachableLearnset = s{camel(k)}TeachableLearnset,")
        if st["evo"]:
            nxt = fam["stages"][i + 1]["key"]
            info.append(f"        .evolutions = EVOLUTION({{EVO_LEVEL, {st['evo']}, SPECIES_{nxt}}}),")
        info.append("    },\n")

open(f"{OUT}/djurali_families.h", "w").write("\n".join(info))
open(f"{OUT}/djurali_graphics.h", "w").write("// Djurali sprites. Generated by tools/djurali/gen.py\n" + "".join(gfx_decl))
open(f"{OUT}/djurali_learnsets.h", "w").write("\n".join(learn))
open(f"{OUT}/species_enum.txt", "w").write("\n".join(species_enum))
open(f"{OUT}/natdex_enum.txt", "w").write("\n".join(natdex_enum))
open(f"{OUT}/dex_macro.txt", "w").write("\n".join(dex_macro))

# reference doc
md.append("# Djurali Regional Pokédex\n")
md.append(f"{len(all_species)} Pokémon. Stats order: HP / Atk / Def / Spe / SpA / SpD.\n")
num = 0; region = None
for fam in FAMILIES:
    if fam["region"] != region:
        region = fam["region"]
        md.append(f"\n## {region}\n")
        md.append("| # | Name | Type | HP | Atk | Def | Spe | SpA | SpD | Total | Evolves | Abilities |")
        md.append("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for i, st in enumerate(fam["stages"]):
        num += 1
        evo = f"Lv {st['evo']} → {fam['stages'][i+1]['name']}" if st["evo"] else "—"
        ab = ", ".join(a.replace('_',' ').title() for a in st["abil"] if a != "NONE")
        t = "/".join(x.title() for x in st["types"])
        s = st["stats"]
        md.append(f"| {num:03d} | {st['name']} | {t} | {s[0]} | {s[1]} | {s[2]} | {s[3]} | {s[4]} | {s[5]} | {sum(s)} | {evo} | {ab} |")
    md.append(f"\n*{fam['stages'][0]['name']} line: {fam['note']}*\n")
open(f"{OUT}/DJURALI_DEX.md", "w").write("\n".join(md))
print("species:", len(all_species))

# ---------- TM / HM compatibility (porymoves format, filtered by the build) ----------
TYPE_TMS = {
 "NORMAL":["RETURN","FACADE","SECRET_POWER","STRENGTH","CUT"],
 "DARK":["TAUNT","TORMENT","THIEF","SNATCH","CUT","DIG"],
 "GHOST":["SHADOW_BALL","TORMENT","CALM_MIND","TAUNT"],
 "GROUND":["EARTHQUAKE","DIG","SANDSTORM","ROCK_TOMB","ROCK_SMASH","STRENGTH"],
 "STEEL":["IRON_TAIL","REFLECT","ROCK_SMASH","STRENGTH"],
 "WATER":["WATER_PULSE","SURF","WATERFALL","DIVE","RAIN_DANCE","ICE_BEAM","BLIZZARD","HAIL"],
 "ICE":["ICE_BEAM","BLIZZARD","HAIL","WATER_PULSE"],
 "FLYING":["AERIAL_ACE","STEEL_WING","FLY"],
 "ELECTRIC":["THUNDERBOLT","THUNDER","SHOCK_WAVE","FLASH","LIGHT_SCREEN","RAIN_DANCE"],
 "BUG":["GIGA_DRAIN","CUT","AERIAL_ACE"],
 "PSYCHIC":["PSYCHIC","CALM_MIND","LIGHT_SCREEN","REFLECT","SKILL_SWAP","FLASH","SAFEGUARD"],
 "FIGHTING":["FOCUS_PUNCH","BULK_UP","BRICK_BREAK","ROCK_SMASH","STRENGTH","ROCK_TOMB"],
 "POISON":["TOXIC","SLUDGE_BOMB","TAUNT"],
 "DRAGON":["DRAGON_CLAW","ROAR","EARTHQUAKE","IRON_TAIL","FLAMETHROWER"],
 "FIRE":["FLAMETHROWER","FIRE_BLAST","OVERHEAT","SUNNY_DAY","ROAR"],
 "GRASS":["BULLET_SEED","GIGA_DRAIN","SOLAR_BEAM","SUNNY_DAY","SAFEGUARD","CUT"],
 "ROCK":["ROCK_TOMB","SANDSTORM","EARTHQUAKE","ROCK_SMASH","STRENGTH","IRON_TAIL"],
 "FAIRY":["CALM_MIND","LIGHT_SCREEN","SAFEGUARD","FLASH"],
}
UNIVERSAL = ["PROTECT","TOXIC","HIDDEN_POWER","FRUSTRATION","RETURN","DOUBLE_TEAM","FACADE","SECRET_POWER","REST","ATTRACT"]
pory = {}
for fam in FAMILIES:
    famtypes = []
    for st in fam["stages"]:
        for t in st["types"]:
            if t not in famtypes: famtypes.append(t)
    for i, st in enumerate(fam["stages"]):
        tms = list(UNIVERSAL)
        for t in famtypes:
            tms += TYPE_TMS[t]
        if i == len(fam["stages"]) - 1:
            tms.append("HYPER_BEAM")
        if fam["stages"][0]["key"] == "DEVLET":   # starter: must be able to clear field obstacles
            tms += ["CUT","STRENGTH","ROCK_SMASH","DIG","BRICK_BREAK"]
        tms = ["MOVE_" + m for m in dict.fromkeys(tms)]
        for m in tms: chk("", m, moves_h)
        pory[st["key"]] = {
            "LevelMoves": [{"Level": lv, "Move": "MOVE_" + mv} for lv, mv in fam["_ls"]],
            "TMMoves": tms, "EggMoves": [], "TutorMoves": [],
        }
if missing:
    print("MISSING TM moves:", missing); sys.exit(1)
json.dump(pory, open(f"{OUT}/djurali.json", "w"), indent=2)
print("tm entries:", len(pory))
