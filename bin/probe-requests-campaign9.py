#!/usr/bin/env python3
"""
Ninth campaign: what the CLI asks of the model, request by request, with no
model call (data/campaign9/PROTOCOL.md, step 0 and "What this campaign does
not control").

The CLI is run as bin/generate-campaign9.sh runs it, with the same
environment, flags, tools and sandbox settings, in a working copy under /tmp,
but pointed at the stand-in for the API that bin/agent-sandbox.py's probe
uses, with a dummy key. The stand-in answers the agent's requests with tool
calls, in rounds of three (a shell command, a file read and a file write),
seven rounds by default: 21 tool calls, as many turns as bin/agent-sandbox.py's
probe takes. Then it ends the session. Of each request to /v1/messages it
records the fields that set what the model does: the model, `thinking`,
`output_config` (the effort), `max_tokens`, the beta flags of the request's
anthropic-beta header, and the effort a message of the conversation carries
in its own `output_config`, if one does. Of the agent's first request it also
records what the CLI gives the model besides the prompt, by size and name
only: the size of each block of the system prompt and the headings of its
sections, and the tools, each with the size of its description. No text of
the system prompt but its headings is printed, since its "Environment"
section describes the machine. No other header is read and nothing is kept
on disk.

It prints one line per request, and a last line that says whether every
request of the agent named the model and the effort it was given and asked
for adaptive thinking. It exits with 1 if one did not.

Usage:
    ./bin/probe-requests-campaign9.py                         # the runs': claude-opus-5-5, --effort high
    ./bin/probe-requests-campaign9.py --model claude-sonnet-5 --effort none
        the earlier campaigns' configuration: no effort flag
    ./bin/probe-requests-campaign9.py --arm s                 # with the s9 settings
    ./bin/probe-requests-campaign9.py --rounds 1              # 3 tool calls, 4 requests

The check used a key; the runs use the plan's login. Whether the CLI chooses
anything by kind of account is not something this can see.
"""

import argparse
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading

sys.dont_write_bytecode = True

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = "Bash,Read,Write,Edit,Glob,Grep"


def load_sandbox():
    spec = importlib.util.spec_from_file_location("agent_sandbox", os.path.join(ROOT, "bin", "agent-sandbox.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--model", default="claude-opus-5-5")
    ap.add_argument("--effort", default="high", help='the --effort flag, or "none" for no flag')
    ap.add_argument("--arm", default="m", choices=("m", "s"))
    ap.add_argument("--max-budget", default="10")
    ap.add_argument("--rounds", type=int, default=7, help="rounds of three tool calls (default 7)")
    args = ap.parse_args()

    sb = load_sandbox()
    claude_bin = os.environ.get("CLAUDE_BIN") or os.path.realpath(shutil.which("claude") or "claude")
    javac = shutil.which("javac")
    if not javac:
        sys.exit("javac not on PATH")
    jdk_bin = os.path.dirname(os.path.realpath(javac))
    version = subprocess.run([claude_bin, "--version"], capture_output=True, text=True).stdout.strip()

    work = tempfile.mkdtemp(prefix="w-", dir="/tmp")
    own = tempfile.mkdtemp(prefix="t-", dir="/tmp")
    with open(os.path.join(work, "hello.txt"), "w") as fh:
        fh.write("hello from the request probe\n")
    settings_file = os.path.join(own, "settings.json")
    with open(settings_file, "w") as fh:
        json.dump(sb.settings(work, args.arm, jdk_bin), fh)

    captured = []

    class Recording(sb.Handler):
        def do_POST(self):
            if self.path.split("?")[0].endswith("/v1/messages"):
                body = self._body()
                try:
                    req = json.loads(body)
                except ValueError:
                    req = {}
                tools = [t for t in req.get("tools") or [] if isinstance(t, dict)]
                names = [t.get("name") for t in tools]
                system = req.get("system")
                blocks = system if isinstance(system, list) else [{"text": system or ""}]
                texts = [b.get("text", "") if isinstance(b, dict) else str(b) for b in blocks]
                captured.append({
                    "agent": "Bash" in names,
                    "model": req.get("model"),
                    "thinking": req.get("thinking"),
                    "output_config": req.get("output_config"),
                    "max_tokens": req.get("max_tokens"),
                    "betas": sorted(b.strip() for b in (self.headers.get("anthropic-beta") or "").split(",") if b.strip()),
                    "message_efforts": [(m.get("output_config") or {}).get("effort")
                                        for m in req.get("messages") or []
                                        if isinstance(m, dict) and "output_config" in m],
                    "system_sizes": [len(t) for t in texts],
                    "headings": [l.strip() for t in texts for l in t.splitlines() if l.startswith("# ")],
                    "tools": [(t.get("name"), len(t.get("description") or ""), bool(t.get("defer_loading")))
                              for t in tools],
                })
                # hand the body on to the stand-in's own handler
                if self.headers.get("transfer-encoding"):
                    del self.headers["transfer-encoding"]
                if self.headers.get("content-length"):
                    del self.headers["content-length"]
                self.headers["content-length"] = str(len(body))
                self.rfile = io.BufferedReader(io.BytesIO(body))
            return super().do_POST()

    steps = []
    for i in range(1, args.rounds + 1):
        steps += [
            (f"ls{i}", "Bash", {"command": "ls", "description": "List the working copy"}),
            (f"read{i}", "Read", {"file_path": os.path.join(work, "hello.txt")}),
            (f"write{i}", "Write", {"file_path": os.path.join(work, f"out-{i}.txt"),
                                    "content": "written by the request probe\n"}),
        ]
    server = sb.StandIn(steps)
    server.RequestHandlerClass = Recording
    threading.Thread(target=server.serve_forever, daemon=True).start()

    env = sb.environment(os.path.expanduser("~"), own)
    env["ANTHROPIC_BASE_URL"] = f"http://127.0.0.1:{server.server_address[1]}"
    env["ANTHROPIC_API_KEY"] = "stand-in-no-key"
    cmd = [claude_bin, "-p", "Say ok.", "--model", args.model]
    if args.effort != "none":
        cmd += ["--effort", args.effort]
    cmd += ["--restricted", "--strict-mcp-config", "--disable-slash-commands",
            "--tools", TOOLS, "--settings", settings_file,
            "--permission-mode", "acceptEdits", "--permission-prompts", "none",
            "--no-session-persistence", "--max-turns", "50", "--max-budget-usd", args.max_budget,
            "--output-format", "stream-json", "--verbose"]
    try:
        run = subprocess.run(cmd, cwd=work, env=env, stdin=subprocess.DEVNULL,
                             capture_output=True, text=True, timeout=600)
        stream, code = run.stdout, run.returncode
    except subprocess.TimeoutExpired:
        stream, code = "", "timed out"
    server.shutdown()
    wrote = sum(os.path.exists(os.path.join(work, f"out-{i}.txt")) for i in range(1, args.rounds + 1))
    shutil.rmtree(work, ignore_errors=True)
    shutil.rmtree(own, ignore_errors=True)

    init = {}
    for line in stream.splitlines():
        try:
            o = json.loads(line)
        except ValueError:
            continue
        if isinstance(o, dict) and o.get("type") == "system" and o.get("subtype") == "init":
            init = o
            break

    flag = f"--effort {args.effort}" if args.effort != "none" else "no effort flag"
    print(f"CLI {version}; --model {args.model}, {flag}; arm {args.arm}; exit {code}")
    print(f"the session's first event: model {init.get('model')}, CLI {init.get('claude_code_version')}, "
          f"per-turn effort active {init.get('per_turn_effort_active')}")
    print(f"the stand-in's {len(steps)} tool calls ran: {'yes' if wrote == args.rounds else 'no'} "
          f"(the files written by the last of each round: {wrote} of {args.rounds} are there)")
    agent = [r for r in captured if r["agent"]]
    side = [r for r in captured if not r["agent"]]
    print(f"requests to /v1/messages: {len(captured)}, of the agent {len(agent)}, on the side {len(side)}")
    for i, r in enumerate(agent, 1):
        efforts = r["message_efforts"]
        print(f"  agent {i}: model {r['model']}; thinking {json.dumps(r['thinking'], sort_keys=True)}; "
              f"output_config {json.dumps(r['output_config'], sort_keys=True)}; max_tokens {r['max_tokens']}; "
              f"messages with an effort of their own {len(efforts)}"
              + (f" ({', '.join(sorted(set(str(e) for e in efforts)))})" if efforts else ""))
    betas = sorted({tuple(r["betas"]) for r in agent})
    for b in betas:
        print(f"  beta flags of the agent's requests: {', '.join(b) or 'none'}")
    if agent:
        first = agent[0]
        print(f"  the agent's first request: a system prompt of {len(first['system_sizes'])} blocks, "
              f"{', '.join(str(n) for n in first['system_sizes'])} characters")
        print(f"    its sections: {'; '.join(first['headings']) or 'none'}")
        print(f"    tools: " + "; ".join(f"{n} ({d} characters{', deferred' if dl else ''})"
                                         for n, d, dl in first["tools"]))
    for r in side:
        print(f"  on the side: model {r['model']}; thinking {json.dumps(r['thinking'], sort_keys=True)}; "
              f"output_config {json.dumps(r['output_config'], sort_keys=True)}")

    want_effort = None if args.effort == "none" else args.effort
    bad = []
    if len(agent) < len(steps) + 1:
        bad.append(f"{len(agent)} agent requests, where the stand-in's {len(steps)} tool calls make {len(steps) + 1}")
    for i, r in enumerate(agent, 1):
        effort = (r["output_config"] or {}).get("effort")
        if r["model"] != args.model:
            bad.append(f"request {i} names the model {r['model']}")
        if want_effort and effort != want_effort:
            bad.append(f"request {i} has effort {effort}")
        if want_effort and any(e != want_effort for e in r["message_efforts"]):
            bad.append(f"a message of request {i} has effort {sorted(set(map(str, r['message_efforts'])))}")
        if (r["thinking"] or {}).get("type") != "adaptive":
            bad.append(f"request {i} has thinking {r['thinking']}")
    if bad:
        print("NOT AS GIVEN: " + "; ".join(bad))
        sys.exit(1)
    print(f"every request of the agent names {args.model}"
          + (f", has effort {want_effort}, as has every message that carries an effort of its own,"
             if want_effort else "")
          + " and asks for adaptive thinking")


if __name__ == "__main__":
    main()
