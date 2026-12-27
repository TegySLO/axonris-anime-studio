# production_bible.py -- renders scene_pipeline.generate_full_episode() output
# as one markdown file to read and approve before any credits are spent.
# Also the command-line entry point:
#
#   python production_bible.py --premise premise.txt --anchor anchor.txt --scenes 4 --out ep01.md
import argparse
import json
import os

import scene_pipeline

# G-1246 section 5's estimate for Anime Studio 1080p, not a quoted price.
CREDITS_PER_SEC_1080P = 2.5


def _quote(text: str) -> str:
    return "\n".join(f"> {line}" for line in text.strip().splitlines())


def _summary(episode: dict) -> list[str]:
    shots = episode["shots"]
    paid = sum(s["duration_sec"] or 0 for s in shots if s["render_tier"] == "HIGGSFIELD_SAKUGA_1080P")
    total = sum(s["duration_sec"] or 0 for s in shots)
    to_check = sum(len(x["warnings"]) for x in episode["scenes"] + shots)
    invalid = [s for s in shots if not s["valid"]]

    if episode["ready_to_generate"]:
        lines = ["**Status: all automatic checks passed.** Read the scenes and prompts below before spending credits."]
    else:
        lines = ["**Status: NOT READY -- do not spend credits yet.**", ""]
        lines += [f"- `{sid}` has no shots: {err}" for sid, err in episode["scene_errors"].items()]
        lines += [f"- `{s['shot_id']}`: {err}" for s in invalid for err in s["errors"]]
        lines += [f"- Visual Anchor: {err}" for err in episode["preflight"]["anchor_errors"]]
    lines += [
        "",
        f"- {len(episode['scenes'])} scenes, {len(shots)} shots, {total:g} s in total",
        f"- {paid:g} s on Higgsfield, roughly {paid * CREDITS_PER_SEC_1080P:g} credits for one take of each shot "
        f"(at about {CREDITS_PER_SEC_1080P:g} credits/s, the G-1246 estimate; check the current price)",
        f"- {total - paid:g} s as free parallax",
    ]
    if to_check:
        lines.append(f"- {to_check} point(s) marked **Check** below need a human decision")
    if any(s["dialogue"] for s in episode["scenes"]):
        lines.append("- Durations are provisional: record the dialogue first, then lengthen shots to fit it")
    return lines


def _shot_section(shot: dict) -> list[str]:
    camera = shot["camera"]
    axis = shot["screen_axis"]
    duration = f"{shot['duration_sec']:g} s" if shot["duration_sec"] else "duration missing"
    lines = [
        f"### Shot {shot['shot_id']}{'' if shot['valid'] else ' -- NEEDS FIX'}",
        "",
        f"- **Render:** {shot['render_tier']}, {duration}, {shot['continuity_mode']}",
        f"- **Camera:** {camera['shot_size']}, {camera['lens']}, {camera['movement']}",
        f"- **Axis:** subject {axis['subject_side']}, facing {axis['facing_direction']}",
        f"- **Action:** {shot['action']}",
        f"- **Start frame:** {shot['start_frame']}",
        f"- **End frame:** {shot['end_frame']}",
    ]
    lines += [f'- **Says ({d["speaker"]}):** "{d["line"]}"' for d in shot.get("dialogue") or []]
    lines += [f"- **Error:** {e}" for e in shot["errors"]]
    lines += [f"- **Check:** {w}" for w in shot["warnings"]]
    if shot["prompt"]:
        lines += ["", "```text", shot["prompt"], "```"]
    return lines + [""]


def render_production_bible(episode: dict, title: str = "Production bible") -> str:
    lines = [f"# {title}", ""]
    if not episode.get("world_physics_doc_used"):
        lines += [
            "**WORLD PHYSICS GUARD OFF:** no `00_world_physics.md` was found in this project's "
            "studio_knowledge/ -- every persona is writing without the world's own hard limits "
            "(what exists yet, what a character's power can/can't do, reserved colors). Add one "
            "(see README) before trusting generated prompts against canon.", "",
        ]
    lines += [*_summary(episode), "",
             "## Premise", "", _quote(episode["premise"]), "",
             "## Visual Anchor", "", _quote(episode["visual_anchor"]), ""]

    questions = [(s["scene_id"], q) for s in episode["scenes"] for q in s["open_questions"]]
    if questions:
        lines += ["## Open questions for the author", "", *[f"- `{sid}`: {q}" for sid, q in questions], ""]

    for scene in episode["scenes"]:
        lines += [
            f"## {scene['scene_id']} -- {scene['title']} ({scene['function']})", "",
            f"**Location:** {scene['location']}  ",
            f"**Purpose:** {scene['purpose']}", "",
            scene["scenario"], "",
            *[f"- **Check:** {w}" for w in scene["warnings"]],
            *([""] if scene["warnings"] else []),
        ]
        if scene["dialogue"]:
            lines += [*[f"- **{d['speaker']}:** \"{d['line']}\"" for d in scene["dialogue"]], ""]
        if scene["scene_id"] in episode["scene_errors"]:
            lines += [f"**No shots:** {episode['scene_errors'][scene['scene_id']]}", ""]
        for shot in episode["shots"]:
            if shot["scene_id"] == scene["scene_id"]:
                lines += _shot_section(shot)
    return "\n".join(lines).rstrip() + "\n"


def write_production_bible(episode: dict, output_path: str, title: str = "Production bible") -> str:
    """Write the markdown plus a .json twin that later steps can load."""
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(render_production_bible(episode, title))
    with open(os.path.splitext(output_path)[0] + ".json", "w", encoding="utf-8") as f:
        json.dump(episode, f, ensure_ascii=False, indent=2)
    return output_path


def main(argv: list[str] | None = None) -> int:
    knowledge = os.path.join(os.path.dirname(os.path.abspath(__file__)), "studio_knowledge")
    parser = argparse.ArgumentParser(description="Write an episode's scenes, shots and video prompts.")
    parser.add_argument("--premise", required=True, help="text file with the story premise")
    parser.add_argument("--anchor", required=True, help="text file with the approved Visual Anchor (60-100 words)")
    parser.add_argument("--scenes", type=int, default=4)
    parser.add_argument("--out", required=True, help="markdown file to write (a .json is written next to it)")
    parser.add_argument("--title", default="Production bible")
    parser.add_argument("--tier", default="tier_1")
    parser.add_argument("--avant-excluded-colors", default="",
                        help="comma-separated hex codes (from --anchor) that must not appear in any "
                             "pre-reveal/is_avant shot -- e.g. a power's signature color before it exists "
                             "yet in the story. Leave empty for a story with no such split.")
    parser.add_argument("--anti-aura-lock", action="store_true",
                        help="for a project using a glow-style Higgsfield model: stamp a fixed sentence into "
                             "[LIGHTING & PALETTE] keeping any glow confined to its named light source, so a "
                             "non-wizard character doesn't read as having a magic body aura. Off by default.")
    args = parser.parse_args(argv)
    if not args.out.lower().endswith(".md"):
        parser.error("--out must end in .md")

    with open(args.premise, encoding="utf-8") as f:
        premise = f.read().strip()
    with open(args.anchor, encoding="utf-8") as f:
        anchor = f.read().strip()
    avant_excluded_colors = {c.strip() for c in args.avant_excluded_colors.split(",") if c.strip()}
    episode = scene_pipeline.generate_full_episode(
        premise, anchor, args.scenes, knowledge, os.path.join(knowledge, "lessons_learned.jsonl"), args.tier,
        avant_excluded_colors=avant_excluded_colors, anti_aura_lock=args.anti_aura_lock)
    write_production_bible(episode, args.out, args.title)
    print(f"{args.out}: {'checks passed' if episode['ready_to_generate'] else 'NOT READY, see the top of the file'}")
    return 0 if episode["ready_to_generate"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
