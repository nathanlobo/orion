from voice.locomotion_intent import build_prompt, parse_llm_response


def test_prompt_preserves_json_examples_and_inserts_user_text():
    prompt = build_prompt('walk forward a meter')

    assert '{"reply":"Sure, heading forward a meter."' in prompt
    assert 'User: walk forward a meter' in prompt


def test_parse_walk_intent():
    intent = parse_llm_response(
        '{"reply":"Sure, heading forward a meter.","action":"walk",'
        '"distance_m":1.0,"angle_deg":0.0}'
    )

    assert intent.reply == 'Sure, heading forward a meter.'
    assert intent.action == 'walk'
    assert intent.distance_m == 1.0
    assert intent.angle_deg == 0.0


def test_invalid_or_malformed_model_output_never_becomes_motion():
    for raw in ('not json', '{"action":"walk","distance_m":NaN}'):
        intent = parse_llm_response(raw)

        assert intent.action == 'none'
        assert intent.distance_m == 0.0
        assert intent.angle_deg == 0.0
        assert intent.reply


def test_intent_limits_reject_unbounded_commands():
    intent = parse_llm_response(
        '{"reply":"Go","action":"walk","distance_m":4.0,"angle_deg":0.0}'
    )

    assert intent.action == 'none'
    assert intent.distance_m == 0.0
