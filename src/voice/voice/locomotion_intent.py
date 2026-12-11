from dataclasses import dataclass
import json
import math


MAX_DISTANCE_M = 1.0
MAX_ANGLE_DEG = 180.0
FALLBACK_REPLY = "Sorry, I didn't understand that. Could you say it again?"

SYSTEM_PROMPT = """You are Orion, a helpful humanoid robot. Speak casually and naturally.
Return exactly one JSON object with the keys reply, action, distance_m, angle_deg.
Use action only from: none, walk, turn, stop. Keep reply short and natural.
Use walk with a signed distance in meters (forward positive, backward negative),
turn with a signed angle in degrees (left positive, right negative), stop to halt,
and none for conversation. Distances must be within -1.0 to 1.0 meters and angles
within -180 to 180 degrees. Never invent extra keys or wrap the object in markdown.
Examples:
User: come over here / walk forward a meter
{"reply":"Sure, heading forward a meter.","action":"walk","distance_m":1.0,"angle_deg":0.0}
User: step back a bit
{"reply":"Backing up half a meter.","action":"walk","distance_m":-0.5,"angle_deg":0.0}
User: turn left 90 degrees
{"reply":"Turning left.","action":"turn","distance_m":0.0,"angle_deg":90.0}
User: turn around
{"reply":"Turning around.","action":"turn","distance_m":0.0,"angle_deg":180.0}
User: stop / hold on
{"reply":"Stopping right here.","action":"stop","distance_m":0.0,"angle_deg":0.0}
User: hey Orion, how are you?
{"reply":"Doing good! Ready whenever you are.","action":"none","distance_m":0.0,"angle_deg":0.0}

User: {utterance}
JSON:"""


@dataclass(frozen=True)
class LocomotionIntent:
    reply: str
    action: str
    distance_m: float = 0.0
    angle_deg: float = 0.0


def _fallback():
    return LocomotionIntent(reply=FALLBACK_REPLY, action='none')


def build_prompt(utterance):
    return SYSTEM_PROMPT.replace('{utterance}', utterance.strip())


def parse_llm_response(raw_response):
    try:
        payload = json.loads(raw_response)
    except (TypeError, json.JSONDecodeError):
        return _fallback()

    if not isinstance(payload, dict):
        return _fallback()
    reply = payload.get('reply')
    action = payload.get('action')
    distance = payload.get('distance_m', 0.0)
    angle = payload.get('angle_deg', 0.0)
    if not isinstance(reply, str) or not reply.strip():
        return _fallback()
    if action not in ('none', 'walk', 'turn', 'stop'):
        return _fallback()
    if not _finite_number(distance) or not _finite_number(angle):
        return _fallback()
    if abs(distance) > MAX_DISTANCE_M or abs(angle) > MAX_ANGLE_DEG:
        return _fallback()
    if action == 'walk' and (distance == 0.0 or angle != 0.0):
        return _fallback()
    if action == 'turn' and (angle == 0.0 or distance != 0.0):
        return _fallback()

    if action in ('none', 'stop'):
        distance = 0.0
        angle = 0.0
    return LocomotionIntent(
        reply=reply.strip(),
        action=action,
        distance_m=float(distance),
        angle_deg=float(angle),
    )


def _finite_number(value):
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
    )
