# character_voice_assignment.py -- per-character TTS voice assignment (a
# consistent voice_id reused for one character across the whole episode,
# per studio_knowledge/character_voices.json), emotion-directed TTS request
# building, and a deterministic check that a single shot's dialogue isn't
# carrying more distinct speakers than one frame can reasonably hold.
#
# Real Higgsfield model limits grounding build_elevenlabs_dialogue_requests
# (checked models_explore(type='audio') 2026-12-27): elevenlabs_v4 allows
# up to 10 voices and 10,000 chars total per call; elevenlabs_v4_turbo
# allows only ONE voice per call (not used here for that reason).
import json


def load_voice_registry(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def resolve_dialogue_voices(dialogue: list[dict], voice_registry: dict) -> tuple[list[dict], list[str]]:
    """Attaches each entry's registered voice_type/voice_id. A speaker
    missing from the registry is a real error, never a silent guess --
    the whole point of this registry is that a character's voice is
    chosen once and never improvised per line."""
    resolved = []
    errors = []
    for entry in dialogue:
        if entry.get("channel") == "on_screen_text":
            resolved.append(dict(entry))
            continue
        speaker = entry.get("speaker")
        voice = voice_registry.get(speaker)
        if voice is None:
            errors.append(f"speaker '{speaker}' has no assigned voice in the registry")
            continue
        resolved.append({**entry, "voice_type": voice["voice_type"], "voice_id": voice["voice_id"]})
    return resolved, errors


def validate_emotion_present(dialogue: list[dict], min_words: int = 2) -> list[str]:
    """Each line needs a real delivery/emotion note, not a missing field
    or a single generic placeholder word ("happy") -- Blaz's own
    "da ni generično" requirement, enforced as a word-count floor since
    note quality itself isn't something a deterministic check can judge."""
    errors = []
    for entry in dialogue:
        emotion = (entry.get("emotion") or "").strip()
        if len(emotion.split()) < min_words:
            line_preview = (entry.get("line") or "")[:30]
            errors.append(
                f"dialogue '{line_preview}...' has no real emotion note (need >= {min_words} words)"
            )
    return errors


def check_shot_speaker_complexity(shots: list[dict], max_distinct_speakers: int = 2) -> list[str]:
    """A shot carrying more than max_distinct_speakers distinct voices is
    too much for one frame/prompt to stage clearly -- split into another
    shot instead of cramming every speaker into one kader."""
    warnings = []
    for shot in shots:
        speakers = {d.get("speaker") for d in (shot.get("dialogue") or [])}
        if len(speakers) > max_distinct_speakers:
            warnings.append(
                f"shot '{shot.get('shot_id')}' has {len(speakers)} distinct speakers "
                f"{sorted(speakers)} -- split into more shots instead of cramming into one"
            )
    return warnings


def build_elevenlabs_dialogue_requests(
    resolved_dialogue: list[dict], max_chars_per_request: int = 10000, max_voices_per_request: int = 10
) -> list[dict]:
    """Batches resolved dialogue entries into one or more elevenlabs_v4
    request param dicts, respecting Higgsfield's real per-call limits."""
    requests: list[dict] = []
    current_turns: list[dict] = []
    current_chars = 0
    current_voices: set[tuple[str, str]] = set()

    for entry in resolved_dialogue:
        text = entry["line"]
        voice_key = (entry["voice_type"], entry["voice_id"])
        projected_voices = len(current_voices | {voice_key})
        projected_chars = current_chars + len(text)
        if current_turns and (projected_chars > max_chars_per_request or projected_voices > max_voices_per_request):
            requests.append({"model": "elevenlabs_v4", "dialogue": current_turns})
            current_turns = []
            current_chars = 0
            current_voices = set()
        current_turns.append({"text": text, "voice_type": entry["voice_type"], "voice_id": entry["voice_id"]})
        current_chars += len(text)
        current_voices.add(voice_key)

    if current_turns:
        requests.append({"model": "elevenlabs_v4", "dialogue": current_turns})
    return requests


_QWEN_INSTRUCTION_MAX_CHARS = 128


def build_qwen_audio_tts_requests(resolved_dialogue: list[dict]) -> list[dict]:
    """G-1263.md finding #1: elevenlabs_v4's dialogue turns are only
    {text, voice_type, voice_id} -- there is no per-turn emotion field on
    that model (confirmed via models_explore), so entry["emotion"] has
    nowhere to go there. qwen_audio_tts (same Higgsfield MCP, verified
    live) has a real `instruction` field (<=128 chars) plus speech_rate/
    pitch_rate. One request per line -- qwen_audio_tts takes a single
    voice per call, no dialogue-batching like elevenlabs_v4.

    A voice_book entry with pitch_speed_locked (voice_book.py's "brez
    pitch/speed sprememb" rule) never gets a pitch_rate/speech_rate field
    here, even if the caller passed one in -- the lock is enforced at the
    point the request is built, not left to the caller to remember."""
    requests = []
    for entry in resolved_dialogue:
        request = {
            "model": "qwen_audio_tts",
            "prompt": entry["line"],
            "voice_type": entry["voice_type"],
            "voice_id": entry["voice_id"],
            "instruction": (entry.get("emotion") or "")[:_QWEN_INSTRUCTION_MAX_CHARS],
        }
        if not entry.get("pitch_speed_locked"):
            for field in ("pitch_rate", "speech_rate"):
                if field in entry:
                    request[field] = entry[field]
        requests.append(request)
    return requests
