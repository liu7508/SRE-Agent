import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
EXAMPLES_DIR = ROOT / "examples"

ALLOWED_TYPES = {"thought_summary", "action", "approval_request", "final"}
ALLOWED_TOOLS = {
    "Read_Nginx_Log",
    "Check_System_Status",
    "Execute_Shell_Command",
    "Web_Search",
}
ALLOWED_METRICS = {"cpu", "memory", "disk", "network"}
ALLOWED_LOG_TYPES = {"access", "error"}
ALLOWED_RISKS = {"low", "medium", "high"}
SHELL_PATTERNS = [
    re.compile(r"^ps aux$"),
    re.compile(r"^ps -ef$"),
    re.compile(r"^top -b -n 1$"),
    re.compile(r"^netstat -tulpen$"),
    re.compile(r"^netstat -tulpn$"),
    re.compile(r"^netstat -anp$"),
    re.compile(r"^systemctl status [A-Za-z0-9_.@-]+$"),
    re.compile(r"^systemctl restart [A-Za-z0-9_.@-]+$"),
]
BLOCKED_SHELL_CHARS = re.compile(r"[;&|<>`$*?\[\]{}~\n\r]")


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def validate_tool_call(event):
    tool = event.get("tool")
    args = event.get("args")
    require(tool in ALLOWED_TOOLS, f"unsupported tool: {tool}")
    require(isinstance(args, dict), "args must be an object")

    if tool == "Read_Nginx_Log":
        require(set(args) == {"lines_count", "log_type"}, "invalid Read_Nginx_Log args")
        require(isinstance(args["lines_count"], int), "lines_count must be integer")
        require(1 <= args["lines_count"] <= 500, "lines_count out of range")
        require(args["log_type"] in ALLOWED_LOG_TYPES, "invalid log_type")
    elif tool == "Check_System_Status":
        require(set(args) == {"metric"}, "invalid Check_System_Status args")
        require(args["metric"] in ALLOWED_METRICS, "invalid metric")
    elif tool == "Execute_Shell_Command":
        require(set(args) == {"command"}, "invalid Execute_Shell_Command args")
        command = args["command"]
        require(isinstance(command, str), "command must be string")
        require(not BLOCKED_SHELL_CHARS.search(command), f"blocked shell character in: {command}")
        require(any(pattern.match(command) for pattern in SHELL_PATTERNS), f"command not allowlisted: {command}")
    elif tool == "Web_Search":
        require(set(args) == {"query"}, "invalid Web_Search args")
        query = args["query"]
        require(isinstance(query, str), "query must be string")
        require(3 <= len(query) <= 200, "query length out of range")
        require(not re.search(r"token|password|secret|[0-9]{1,3}(\.[0-9]{1,3}){3}", query, re.I), "query is not sanitized")


def validate_event(event):
    require(isinstance(event, dict), "event must be an object")
    event_type = event.get("type")
    require(event_type in ALLOWED_TYPES, f"unsupported event type: {event_type}")

    if event_type == "thought_summary":
        require(set(event) == {"type", "summary", "next_step"}, "invalid thought_summary fields")
        require(event["summary"], "summary is required")
        require(event["next_step"], "next_step is required")
    elif event_type == "action":
        required = {
            "type",
            "thought_summary",
            "plan",
            "tool",
            "args",
            "risk",
            "requires_approval",
            "expected_observation",
        }
        require(set(event) == required, "invalid action fields")
        validate_tool_call(event)
        require(event["risk"] in {"low", "medium"}, "action risk must be low or medium")
        require(event["requires_approval"] is False, "action requires_approval must be false")
        require(isinstance(event["plan"], list) and 1 <= len(event["plan"]) <= 5, "invalid plan")
        require(event["expected_observation"], "expected_observation is required")
    elif event_type == "approval_request":
        required = {
            "type",
            "thought_summary",
            "risk",
            "reason",
            "proposed_action",
            "approval_required",
        }
        require(set(event) == required, "invalid approval_request fields")
        require(event["risk"] in {"medium", "high"}, "approval risk must be medium or high")
        require(event["approval_required"] is True, "approval_required must be true")
        proposed_action = event["proposed_action"]
        require(isinstance(proposed_action, dict), "proposed_action must be object")
        validate_tool_call(proposed_action)
    elif event_type == "final":
        required = {
            "type",
            "incident_summary",
            "root_cause",
            "evidence",
            "actions_taken",
            "current_status",
            "risk",
            "prevention",
            "follow_up_required",
        }
        require(set(event) == required, "invalid final fields")
        require(event["current_status"] in {"resolved", "mitigated", "unresolved", "needs_human_review"}, "invalid current_status")
        require(event["risk"] in ALLOWED_RISKS, "invalid final risk")
        require(isinstance(event["evidence"], list), "evidence must be list")
        require(isinstance(event["actions_taken"], list), "actions_taken must be list")
        require(isinstance(event["prevention"], list), "prevention must be list")
        require(isinstance(event["follow_up_required"], bool), "follow_up_required must be boolean")


def main():
    files = sorted(EXAMPLES_DIR.glob("*.jsonl"))
    require(files, "no example jsonl files found")

    total = 0
    for file_path in files:
        for line_number, line in enumerate(file_path.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            try:
                event = json.loads(line)
            except json.JSONDecodeError as exc:
                raise AssertionError(f"{file_path}:{line_number}: invalid JSON: {exc}") from exc
            try:
                validate_event(event)
            except AssertionError as exc:
                raise AssertionError(f"{file_path}:{line_number}: {exc}") from exc
            total += 1

    print(f"validated {total} example events")


if __name__ == "__main__":
    main()
