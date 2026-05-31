import sys
import json
import subprocess
import os

# Resolve the directory where this script lives — works on any machine
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

def handle_request(request):
    method = request.get("method", "")
    req_id = request.get("id")

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "outreach-agent", "version": "1.0.0"}
            }
        }

    elif method == "tools/list":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "tools": [{
                    "name": "research_person",
                    "description": "Research a person and company. Returns a prep brief, connection points, smart questions, and a cold email draft.",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "person_name": {"type": "string", "description": "Full name of the person"},
                            "linkedin_url": {"type": "string", "description": "LinkedIn profile URL"},
                            "company_url": {"type": "string", "description": "Company website URL"}
                        },
                        "required": ["person_name", "linkedin_url", "company_url"]
                    }
                }]
            }
        }

    elif method == "tools/call":
        args = request.get("params", {}).get("arguments", {})
        person_name = args.get("person_name", "")
        linkedin_url = args.get("linkedin_url", "")
        company_url = args.get("company_url", "")

        try:
            result = subprocess.run(
                [sys.executable, "research.py", person_name, linkedin_url, company_url],
                capture_output=True,
                text=True,
                cwd=BASE_DIR,  # dynamic — works on any machine
                timeout=300
            )
            output = result.stdout if result.stdout else f"Error: {result.stderr}"
        except subprocess.TimeoutExpired:
            output = "Research timed out after 5 minutes."
        except Exception as e:
            output = f"Error: {str(e)}"

        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "content": [{"type": "text", "text": output}]
            }
        }

    elif method == "notifications/initialized":
        return None

    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"}
    }

def main():
    while True:
        try:
            line = sys.stdin.readline()
            if not line:
                break
            line = line.strip()
            if not line:
                continue
            request = json.loads(line)
            response = handle_request(request)
            if response is not None:
                sys.stdout.write(json.dumps(response) + "\n")
                sys.stdout.flush()
        except json.JSONDecodeError:
            continue
        except Exception as e:
            sys.stderr.write(f"Error: {str(e)}\n")
            sys.stderr.flush()

if __name__ == "__main__":
    main()
