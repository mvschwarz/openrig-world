#!/usr/bin/env python3
"""Copy pinned public OpenRig skills; never execute the donor checkout."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
AGENT = ROOT / "rigs/workshop/agents/workshop"
LOCK = AGENT / "pi-skills.lock.json"
PLUGIN = "packages/daemon/assets/plugins/openrig-core"
# Copied and declared for the Claude Code and Codex profiles, but not selected for Pi:
# this skill operates Claude's native compaction, not Pi's RPC runtime.
PI_UNSELECTED = ["claude-compaction-restore"]
# The rig's own skills (not generated); each must also be declared under resources.skills.
BUNDLE_SKILLS = "bundle-skills"
# Notes for the OpenRig versions these bundles still support (bundle.yaml's minimum, 0.8.2) where the pinned text names a
# Studio, daemon or CLI feature that first ships later. Each is (generated file, the one line of the pinned text the note goes under, the
# note's lines). That line must appear exactly once, or the generator stops so the note is read again against the new text.
# Remove a note once the bundles' minimum is the version its feature first ships in.
VERSION_NOTES = [
    ("skills/digests/SKILL.md", "    in Studio, read from the checkout here;", [
        "    - Studio's change page first ships in OpenRig 0.8.5, in the daemon that serves Studio (`rig --version` says which one you run, once the daemon has been restarted since the last upgrade). On 0.8.2 to 0.8.4 this link",
        "      opens nothing, so link the change's pull request or compare page (`https://…`) or the delivery's Work item instead. In a",
        "      post, `write` turns a change's mention into this link, so on those versions first set that link's `target` in the draft",
        "      to the `https://` address or `/work/item/<id>`;",
    ]),
    ("skills/digests/SKILL.md",
     "the tests flags from the run you did at that revision (the counts, never the output); leave them out only when no tests ran.", [
        "",
        "Studio's change page, with the tests you recorded, first ships in OpenRig 0.8.5, in the daemon that serves Studio (`rig --version` says which one you run, once the daemon has been restarted since the last upgrade). On",
        "0.8.2 to 0.8.4 give the tests flags all the same: the manifest keeps them, `rig queue artifact <your delivery row>` prints it",
        "(the commits, the files and the tests), and `git diff <base> <revision>` in the checkout shows the lines. The closing note the",
        "script writes links to the change page, which opens nothing there, so pass your own note as well:",
        "`--note \"Delivered <repo> <revision> (<its pull request's https:// address>); tests <n> passed, <n> failed.\"`",
    ]),
    ("skills/running-a-service/SKILL.md", "the reminder still shows as due.", [
        "",
        "The schedule on the service's page first ships in OpenRig 0.8.5, in the daemon that serves Studio (`rig --version` says which one you run, once the daemon has been restarted since the last upgrade). On 0.8.2 to 0.8.4",
        "Work doesn't show a schedule, so say where it lives instead: \"It runs at 9:00 <zone> on weekdays; that schedule is in the",
        "service's runbook and its reminder, not in Work.\" `rig watchdog show <id>` gives a duty's reminder: its state, how often it",
        "comes and when it last came. Write the id on the duty's line all the same: the page shows its clock from 0.8.5 on.",
    ]),
    ("skills/messaging-the-human/SKILL.md", "add buttons, they do not replace the explanation.", [
        "",
        "The `irreversible` mark first ships in OpenRig 0.8.7, in the daemon (`rig --version` says which one you run, once the daemon",
        "has been restarted since the last upgrade). On 0.8.2 to 0.8.6 a questions file with it is still accepted, but the mark is",
        "dropped and no surface asks the person to confirm, so say in the question itself that its answer can't be undone.",
    ]),
    ("skills/messaging-the-human/SKILL.md", "before you build on it.", [
        "",
        "Each step's own Done, held a moment with Undo, and Already done first ship in OpenRig 0.8.7, in the daemon that serves Studio",
        "(`rig --version` says which one you run, once the daemon has been restarted since the last upgrade). On 0.8.2 to 0.8.6 the",
        "person chooses Done on a step and presses Decide, answers the whole card in its words box, and no card offers Already done.",
        "",
        "The reply for each step marked done first ships in OpenRig 0.8.6, in the daemon (`rig --version` says which one you run, once",
        "the daemon has been restarted since the last upgrade). On 0.8.2 to 0.8.5 a step marked done is still recorded on the decision,",
        "which stays open for the rest, but no `human-answer-progress` reply comes: you hear when the last step is answered. To see",
        "the steps done so far, read the decision's `humanAnswers` with `rig queue show <decision-id> --full --json`.",
    ]),
    ("skills/mission-slice-sop/SKILL.md",
     "  - Studio's Work reads these Verdicts and the daemon doesn't. Under a proof policy, when the slice has no authored checkbox"
     " `## Proof contract`, its Rs are the promises, and an R recorded `Dropped` or `Changed` here still counts toward readiness in"
     " `rig proof show` and the review. An authored checkbox contract's items govern readiness instead.", [
        "  - Reading the Rs as the promises first ships in OpenRig 0.8.7, in the daemon (`rig --version` says which one you run, once",
        "    the daemon has been restarted since the last upgrade), and so does `rig scope` writing a new slice in this shape. On 0.8.2",
        "    to 0.8.6 a slice under a proof policy needs a checkbox `## Proof contract`: without one, its proof reports \"No authored",
        "    proof contract\" and can't be ready. There, keep the `## Proof contract` that `rig scope` writes and give it one checkbox",
        "    item per R, and put the Rs under `## Requirements` in place of its `## Mini-requirements`.",
    ]),
    ("skills/openrig-user/SKILL.md", "   profile of the same name and says so (`replaced_profile`).", [
        "   `rig auth login` first ships in OpenRig 0.8.7, in the CLI (`rig --version` says which one you run). On 0.8.2 to 0.8.6 the",
        "   person signs in with `CODEX_HOME=<home> codex login`, then `rig auth save <name> --codex-home <home>` saves it; on another",
        "   machine they sign in there and you save from here with `--host <its SSH entry> --codex-home <home>`. That sign-in replaces",
        "   the home's active login: if it's another account, seats running on that home stop at their next token refresh, as step 3",
        "   describes for peers.",
    ]),
]


def generate(source, revision, check):
    def git(*args):
        return subprocess.check_output(["git", "-C", str(source), *args])

    if not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise ValueError("Use a full product commit SHA, not a moving branch or tag")
    if git("rev-parse", revision + "^{commit}").decode().strip() != revision:
        raise ValueError("Revision must resolve to the supplied commit")
    manifest_path = PLUGIN + "/.claude-plugin/plugin.json"
    manifest_bytes = git("show", revision + ":" + manifest_path)
    plugin = json.loads(manifest_bytes)
    inputs = {}
    modes = {}
    skills = set()
    prefix = PLUGIN + "/skills/"
    for row in git("ls-tree", "-rz", revision, "--", prefix).split(b"\0"):
        if not row:
            continue
        header, path_bytes = row.split(b"\t", 1)
        mode, kind, oid = header.decode().split()
        path = path_bytes.decode()
        relative = path.removeprefix(prefix)
        skill = relative.split("/", 1)[0]
        if kind != "blob" or mode not in ("100644", "100755"):
            raise ValueError("Expected a regular skill file: " + path)
        destination = "skills/" + relative
        inputs[destination] = path
        modes[destination] = mode
        if relative == skill + "/SKILL.md":
            skills.add(skill)
    if "openrig-user" not in skills or not skills:
        raise ValueError("The pinned plugin has no expected OpenRig skills")
    development = ".agents/skills/developing-openrig/SKILL.md"
    inputs["skills/developing-openrig/SKILL.md"] = development
    inputs["skills/LICENSE"] = PLUGIN + "/LICENSE"
    for dest in ("skills/developing-openrig/SKILL.md", "skills/LICENSE"):
        mode, kind, _ = git("ls-tree", revision, "--", inputs[dest]).decode().split("\t", 1)[0].split()
        if kind != "blob" or mode not in ("100644", "100755"):
            raise ValueError("Expected a regular source file: " + inputs[dest])
        modes[dest] = mode
    skills.add("developing-openrig")
    sources = {dest: git("show", revision + ":" + path) for dest, path in inputs.items()}
    contents = dict(sources)
    for dest, after, note in VERSION_NOTES:
        lines = contents[dest].decode().split("\n") if dest in contents else []
        if lines.count(after) != 1:
            raise ValueError("A version note's line isn't in the pinned text exactly once; read the note again: "
                             + dest + ": " + after)
        at = lines.index(after) + 1
        contents[dest] = "\n".join(lines[:at] + note + lines[at:]).encode()
    # A noted file's sha256 is the file written here; sourceSha256 is the pinned source's.
    records = [{"path": dest, "source": inputs[dest], "mode": modes[dest],
                "sha256": hashlib.sha256(contents[dest]).hexdigest(),
                **({"sourceSha256": hashlib.sha256(sources[dest]).hexdigest()} if contents[dest] != sources[dest] else {})}
               for dest in sorted(contents)]
    lock = {"productRepository": "https://github.com/mvschwarz/openrig",
            "productCommit": revision, "pluginPath": PLUGIN,
            "pluginVersion": plugin["version"],
            "pluginManifestSha256": hashlib.sha256(manifest_bytes).hexdigest(),
            "piUnselectedSkills": PI_UNSELECTED, "skills": sorted(skills), "files": records}
    agent_path = AGENT / "agent.yaml"
    agent = agent_path.read_text()
    extras = sorted(d.name for d in (AGENT / BUNDLE_SKILLS).iterdir() if (d / "SKILL.md").is_file()) \
        if (AGENT / BUNDLE_SKILLS).is_dir() else []
    for name in extras:
        if name in skills:
            raise ValueError("A bundle skill shadows a generated skill: " + name)
        if "{ id: " + name + ", path: " + BUNDLE_SKILLS + "/" + name + " }" not in agent:
            raise ValueError("Declare the bundle skill under resources.skills first: " + name)
    resources = "\n".join("    - { id: " + name + ", path: skills/" + name + " }"
                          for name in sorted(skills))
    pi_selected = sorted((skills - set(PI_UNSELECTED)) | set(extras))
    selection = "      skills: &pi-skills [" + ", ".join(pi_selected) + "]"
    for name, text in [("RESOURCES", resources), ("SELECTION", selection)]:
        pattern = r"(?m)^( *# BEGIN GENERATED PI " + name + r"\n).*?(^ *# END GENERATED PI " + name + r"$)"
        agent, count = re.subn(pattern, lambda m: m[1] + text + "\n" + m[2], agent, flags=re.S)
        if count != 1:
            raise ValueError("Expected one generated " + name + " block")
    expected = {**contents, "pi-skills.lock.json": (json.dumps(lock, indent=2) + "\n").encode(),
                "agent.yaml": agent.encode()}
    extra = {str(f.relative_to(AGENT)) for f in (AGENT / "skills").rglob("*") if f.is_file()} - set(contents)
    if extra:
        raise ValueError("Unexpected generated files; review before removing: " + ", ".join(sorted(extra)))
    for relative, content in expected.items():
        path = AGENT / relative
        mode = int(modes.get(relative, "100644"), 8) & 0o777
        if check:
            if not path.is_file() or path.is_symlink() or path.read_bytes() != content or path.stat().st_mode & 0o777 != mode:
                raise ValueError("Generated file differs: " + relative)
        else:
            if path.is_symlink():
                raise ValueError("Refusing to replace a symlink: " + relative)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
            path.chmod(mode)
    print(("Verified" if check else "Generated") + f" {len(skills)} skills / {len(records)} files at {revision}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True, help="A local public OpenRig Git clone")
    parser.add_argument("--revision", help="Full commit SHA; defaults to the checked-in lock")
    parser.add_argument("--check", action="store_true", help="Verify bytes, modes and selections without writing")
    args = parser.parse_args()
    revision = args.revision or json.loads(LOCK.read_text())["productCommit"]
    generate(args.source, revision, args.check)
