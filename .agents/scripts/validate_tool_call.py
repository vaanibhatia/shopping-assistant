import sys
import json
import re

def main():
    try:
        # Read the JSON payload from stdin
        input_data = sys.stdin.read()
        if not input_data:
            print(json.dumps({"decision": "allow", "reason": "No input received."}))
            return

        payload = json.loads(input_data)
        tool_call = payload.get("toolCall", {})
        tool_name = tool_call.get("name")
        args = tool_call.get("args", {})
        command_line = args.get("CommandLine", "")

        # Only run command validation if the tool is run_command
        if tool_name == "run_command" and command_line:
            # Check for destructive patterns
            destructive_patterns = [
                r"rm\s+-rf\s+/",
                r"rm\s+-rf\s+\*",
                r"del\s+/f\s+/s\s+/q\s+([a-zA-Z]:|\\|/|\*)?",
                r"rd\s+/s\s+/q\s+([a-zA-Z]:|\\|/|\*)?",
                r"format\s+[a-zA-Z]:"
            ]

            for pattern in destructive_patterns:
                if re.search(pattern, command_line, re.IGNORECASE):
                    print(json.dumps({
                        "decision": "deny",
                        "reason": f"Execution blocked: The command '{command_line.strip()}' matches a known destructive pattern."
                    }))
                    return

        # Default to allow if no dangerous pattern was matched
        print(json.dumps({"decision": "allow", "reason": "Command passed security checks."}))

    except Exception as e:
        sys.stderr.write(f"Error in validate_tool_call: {str(e)}\n")
        print(json.dumps({"decision": "deny", "reason": f"Validation script failed: {str(e)}"}))

if __name__ == "__main__":
    main()
