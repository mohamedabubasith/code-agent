import re

def contains_blocking_code(code: str) -> tuple[bool, str]:
    """Check if code contains blocking patterns"""
    
    # Check for input() calls
    if re.search(r'\binput\s*\(', code):
        return True, "Contains input() - will block execution"
    
    # Check for raw_input() calls
    if re.search(r'\braw_input\s*\(', code):
        return True, "Contains raw_input() - will block execution"
    
    # Check for while True without break
    while_true_pattern = r'while\s+True\s*:'
    if re.search(while_true_pattern, code):
        # Check if there's a break statement nearby
        if not re.search(r'\bbreak\b', code):
            return True, "Contains infinite while True loop without break"
    
    # Check for time.sleep with long durations
    sleep_pattern = r'time\.sleep\((\d+)\)'
    matches = re.findall(sleep_pattern, code)
    for match in matches:
        if int(match) > 5:
            return True, f"Contains sleep({match}) which exceeds timeout"
    
    return False, "Code appears safe to execute"
