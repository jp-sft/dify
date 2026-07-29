import json

from core.llm_generator.output_parser.errors import OutputParserError


def parse_json_markdown(json_string: str) -> dict:
    # Get json from the backticks/braces
    json_string = json_string.strip()
    starts = ["```json", "```", "``", "`", "{"]
    ends = ["```", "``", "`", "}"]
    end_index = -1
    start_index = 0
    parsed: dict = {}
    for s in starts:
        start_index = json_string.find(s)
        if start_index != -1:
            if json_string[start_index] != "{":
                start_index += len(s)
            break
    if start_index != -1:
        for e in ends:
            end_index = json_string.rfind(e, start_index)
            if end_index != -1:
                if json_string[end_index] == "}":
                    end_index += 1
                break
    if start_index != -1 and end_index != -1 and start_index < end_index:
        extracted_content = json_string[start_index:end_index].strip()
        try:
            parsed = json.loads(extracted_content)
        except json.JSONDecodeError:
            # try to repair common issues
            # remove control characters
            import re
            extracted_content = re.sub(r'[\x00-\x1f\x7f-\x9f]', '', extracted_content)
            # try to fix missing commas before braces/brackets
            extracted_content = re.sub(r'}\s*{', '}, {', extracted_content)
            extracted_content = re.sub(r']\s*\[', '], [', extracted_content)
            # handle cases where there are trailing commas which json.loads doesn't like
            extracted_content = re.sub(r',\s*([\]}])', r'\1', extracted_content)
            try:
                parsed = json.loads(extracted_content)
            except json.JSONDecodeError:
                # fall back to json_repair if available
                try:
                    from json_repair import repair_json
                    parsed = json.loads(repair_json(extracted_content))
                except ImportError:
                    # re-raise original if fix failed
                    parsed = json.loads(extracted_content)
    else:
        raise ValueError("could not find json block in the output.")

    return parsed


def parse_and_check_json_markdown(text: str, expected_keys: list[str]) -> dict:
    try:
        json_obj = parse_json_markdown(text)
    except json.JSONDecodeError as e:
        raise OutputParserError(f"got invalid json object. error: {e}")
    for key in expected_keys:
        if key not in json_obj:
            raise OutputParserError(
                f"got invalid return object. expected key `{key}` to be present, but got {json_obj}"
            )
    return json_obj
