#!/usr/bin/env python3
"""Floo sandbox env scoping: sandbox-level env vs per-exec env, plus workdir.

Creates one small sandbox (keep-warm 0) in floo-org with sandbox-level
variables, then runs four execs:
  1. plain exec: sees the sandbox-level values, default workdir
  2. exec with --env overrides and -w into a subdir: overrides win,
     a relative file lands in the subdir
  3. plain exec again: overrides are gone, sandbox values are back,
     the file from step 2 is still on disk
  4. exec with an empty --env value: empty string, not unset
Also checks the sandbox list output does not carry the env values.
Terminates the sandbox and verifies the tag list is empty. No model calls.
"""
import json, os, subprocess, time

FLOO = os.path.expanduser("~/.local/bin/floo")
APP = os.environ.get("FLOO_APP", "burst-bench")
RATE_PER_S = 0.0525 / 3600  # small, listed: 1 vCPU + 0.5 GiB

PROBE = r"""
import json, os
print(json.dumps({
    "pwd": os.getcwd(),
    "PP_MODE": os.environ.get("PP_MODE"),
    "PP_REGION": os.environ.get("PP_REGION"),
    "PP_STEP": os.environ.get("PP_STEP"),
}))
"""


def run(args):
    t0 = time.perf_counter()
    p = subprocess.run([FLOO, "--json"] + args, capture_output=True, text=True, timeout=300)
    dt = round(time.perf_counter() - t0, 3)
    try:
        data = json.loads(p.stdout)
    except json.JSONDecodeError:
        data = {"raw_stdout": p.stdout[-500:], "raw_stderr": p.stderr[-500:]}
    return dt, p.returncode, data


def exec_probe(sb, extra):
    wall, rc, data = run(["sandboxes", "exec", sb] + extra + ["--", "python3", "-c", PROBE])
    inner = json.loads(data["data"]["stdout"].strip().splitlines()[-1])
    return {"wall_s": wall, "rc": rc, **inner}


def main():
    _, _, org = run(["orgs", "list"])
    current = [o for o in org["data"]["orgs"] if o["current"]][0]
    assert current["slug"] == "floo-org", f"active org is {current['slug']}, refusing"

    out = {"org": "floo-org", "app": APP, "size": "small", "keep_warm_s": 0, "steps": {}}
    dt, rc, data = run(["sandboxes", "create", "--app", APP, "--size", "small",
                        "--timeout", "600", "--keep-warm", "0",
                        "--env", "PP_MODE=sandbox-level", "--env", "PP_REGION=desk",
                        "--tag", "task=env-scope-guide"])
    sb = data["data"]["id"]
    out["create_wall_s"] = dt
    try:
        # 1. plain exec, and make the subdir step 2 will cd into
        wall, rc, data = run(["sandboxes", "exec", sb, "--", "python3", "-c",
                              PROBE + "\nos.makedirs('pp-sub', exist_ok=True)\n"])
        inner = json.loads(data["data"]["stdout"].strip().splitlines()[-1])
        out["steps"]["plain"] = {"wall_s": wall, "rc": rc, **inner}
        subdir = inner["pwd"].rstrip("/") + "/pp-sub"

        # 2. per-exec overrides + workdir; write a relative file
        wall, rc, data = run(["sandboxes", "exec", sb,
                              "--env", "PP_MODE=exec-level", "--env", "PP_STEP=only-here",
                              "-w", subdir, "--", "python3", "-c",
                              PROBE + "\nopen('marker.txt','w').write('from step 2')\n"])
        inner = json.loads(data["data"]["stdout"].strip().splitlines()[-1])
        out["steps"]["override"] = {"wall_s": wall, "rc": rc, **inner}

        # 3. plain again: overrides gone? file still there?
        wall, rc, data = run(["sandboxes", "exec", sb, "--", "python3", "-c",
                              PROBE + "\nprint(open('pp-sub/marker.txt').read())\n"])
        lines = data["data"]["stdout"].strip().splitlines()
        inner = json.loads(lines[-2])
        out["steps"]["after"] = {"wall_s": wall, "rc": rc, "marker": lines[-1], **inner}

        # 4. empty per-exec value
        out["steps"]["empty"] = exec_probe(sb, ["--env", "PP_MODE="])

        # does the list surface leak env values?
        wall, rc, data = run(["sandboxes", "list", "--app", APP, "--tag", "task=env-scope-guide"])
        blob = json.dumps(data)
        out["list_check"] = {
            "wall_s": wall, "rc": rc,
            "count": len(data.get("data", {}).get("sandboxes", [])),
            "contains_PP_MODE": "PP_MODE" in blob,
            "contains_sandbox_level_value": "sandbox-level" in blob,
            "contains_exec_level_value": "exec-level" in blob,
        }
    finally:
        dt, rc, _ = run(["sandboxes", "terminate", "--yes-i-know-this-destroys-data", sb])
        out["terminate_wall_s"], out["terminate_rc"] = dt, rc
    _, _, data = run(["sandboxes", "list", "--app", APP, "--tag", "task=env-scope-guide"])
    out["final_list_count"] = len(data.get("data", {}).get("sandboxes", []))
    exec_wall = sum(s["wall_s"] for s in out["steps"].values())
    out["exec_wall_total_s"] = round(exec_wall, 3)
    out["modeled_cost_usd"] = round(exec_wall * RATE_PER_S, 6)
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.json")
    json.dump(out, open(path, "w"), indent=2)
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
