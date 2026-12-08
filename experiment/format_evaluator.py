import re


def check(input: str, baseline_output: str, evaluated_output: str, tags: dict[str, str]) -> bool:
    # Same regexes as parse_grades and parse_interestingness_score in pipeline.py.
    header = re.search(r'(?:^|\n)(?:\d+[\.\)]\s*)?(?:#+ *)?Final grades\s*\n', evaluated_output, re.IGNORECASE)
    if not header:
        return False
    grades = 0
    for line in evaluated_output[header.end():].split('\n'):
        line = line.strip()
        if not line:
            continue
        if line.startswith('#') or line.startswith('['):
            break
        if re.match(r'^[\-\*]\s*([^:]+):\s*([A-F][+\-−]?)(?:\s*\(([^)]+)\))?', line):
            grades += 1
    if grades == 0:
        return False
    return re.search(r'Article hindsight analysis interestingness score:\s*(\d+)', evaluated_output, re.IGNORECASE) is not None
