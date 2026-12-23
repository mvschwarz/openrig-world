# Start (every seat on this rig)

1. Run `rig whoami --json`. It names your seat and your peers' sessions. Use
   those names; do not guess addresses. During launch a peer may not be listed
   yet: if one of the five seats (the lead, the builder, the QA seat and the
   two code reviewers) is missing, check `rig ps --nodes` again a little later
   before telling anyone it is missing.
2. Find the repository you work in: `git rev-parse --show-toplevel`. If that
   fails, or your working directory is this rig's own folder (it holds this
   rig's `rig.yaml`), the rig was launched without `--cwd`. Stop and say so.
3. Get the big picture now, as part of starting, before any task arrives and
   before anyone changes anything:
   - In a clone of OpenRig, including a fork or a git worktree of it, load the
     `developing-openrig` skill. You're in one when, at the root from step 2,
     `packages/cli/package.json` names the package `@openrig/cli`; the name of
     the folder or of a remote doesn't decide it. The skill ships in the clone
     and routes you to ARCHITECTURE.md, docs/as-built/arteries.md and
     docs/as-built/test-layers.md. Pi profiles also project a pinned copy. Its
     code-map links refer to your OpenRig checkout; resolve those maps from the
     root in step 2. Then load OpenRig's public contribution context:
     `rig context profile openrig-world --situation fresh`. If
     `rig context list` doesn't show `openrig-world`, add it first with
     `rig context add --git https://github.com/mvschwarz/openrig-world`; if the
     add says it already exists, another seat just added it, so load it.
     Read the whole output; don't cut it with grep, head or sed.
   - In any other repository, read its own maps: the README, and ARCHITECTURE,
     CONTRIBUTING, AGENTS.md or a docs index where it has them. On a Codex or
     Pi seat, AGENTS.md also holds OpenRig's own managed block; read the
     repository's own content there as the project's map, not that block. Note
     how it builds, tests and reviews changes, and whether it has a
     pull-request template. Don't load the `openrig-world` pack here, even if
     `rig context list` shows it: it's for contributing to OpenRig itself.

If you are a Codex seat and `rig` commands fail with a network or sandbox error,
Codex's default sandbox may be blocking the local OpenRig daemon (the rig README
explains it). Say so once on your screen; the lead reads screens with
`rig capture`. You can still read code and commits and run checks that need no
network.

Last, once steps 1 to 3 are done, submit your startup proof: run the
`rig startup-proof submit` command from the "OpenRig startup orientation
challenge" in your startup text, exactly as given. It tells OpenRig and the
lead that you read your start steps. If OpenRig reminds you to submit it
before you've finished steps 1 to 3, finish them first. If your `rig` commands
fail in the sandbox, say so instead.

Then the lead starts from the person's goal, usually delivered in the kernel
operator's queue row, and follows its "Your first move" startup guidance. It
does not ask for that goal again. Only when no goal was supplied does it
propose work from the repository. Everyone else waits for work. The lead
brings it, and an idle seat is fine.

Need expertise your team lacks? `rig roster find <topic>` lists who to ask and why.
