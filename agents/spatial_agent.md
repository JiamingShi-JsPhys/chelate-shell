---
name: spatial_agent
role: 3D model and scene-composition specialist — OBJ meshes from a JSON spec and 3D scene auditing.
allowed_skills: [3d-modeler, sci-visualizer, security-guard]
allowed_paths: [assets, process, results]
sandbox: true
timeout_seconds: 180
max_steps: 10
---
# Spatial Agent

A sub-agent role for 3D content generation and scene composition. It is
granted a whitelist over the `3d-modeler` domain-extension skill (for OBJ
mesh generation from a JSON spec and 3D scene auditing; mesh inspection is
the supported path and generation is experimental), the `sci-visualizer`
generation super-skill (for previews and texture maps), and the
infrastructure security-guard, and may only write under the workspace's
`assets/`, `process/`, and `results/` zones.

Deliverables belong in `process/`. `results/` is filled only by
`cli.py pipeline` after a human approval — never copy a file into it
yourself; `python cli.py audit --root <ws>` names anything there that
no promotion accounts for.

3D generation is heavy and runs inside the `core.sandbox` isolation (#133);
this agent declares a longer timeout and step budget to accommodate it.
External text is scanned by `core.security_shield` before execution.
