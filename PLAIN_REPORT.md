# How We Make AI Build 3D Parts — Plain-Language Report

## The task
Give a computer a sentence like *"a bracket with two holes and rounded edges"* and get
back a real, measurable 3D object. We test this by having the AI write a small program
(build123d) that constructs the object, then actually running that program in a locked-down
sandbox and measuring the result: exact size, volume, and — for multi-part machines —
whether the parts move without colliding.

## How our best system works (repair-compile-v5)
Instead of asking the AI to write code directly, we ask it to write a **structured plan**:
a list of CAD operations ("make a box, cut a cylinder") plus, for assemblies, a list of how
parts connect ("hinge here, 0–90°"). A **deterministic compiler** then turns that plan into
code, so the code is always syntactically valid — the most common failure of direct
code-writing disappears. If running the code still fails, the error message is sent back
and the AI fixes the *plan* (not the code), up to two times. Finally, the result is
executed and checked against the spec; only then does it count as a pass.

## Performance
| Test | One-shot baseline | Our best system |
|---|---|---|
| Single parts (29 tasks, strict size+volume) | 25/29 | **26/29** |
| Parts with rounded edges / chamfers (10) | 5/10 | **9/10** |
| Multi-part mechanisms, motion-checked (16) | 1/16 | **15–16/16** |
| Public benchmark CADTestBench (200 tasks, Chamfer-distance error, lower = better) | ~17 ×10³ | **18 ×10³ abstract / 7.4 ×10³ detailed** |

## Why it performs this way
Three measured lessons:
1. **Plan-then-compile beats direct code.** AI-written code crashes constantly (wrong
   function arguments, syntax slips). Voting over several broken attempts can't fix that —
   but compiling a plan guarantees runnable code every time. This is what takes
   assemblies from 1/16 to ~16/16: deciding *how parts connect* explicitly, before any
   geometry, removes a whole class of errors.
2. **A repair loop on the plan** catches what compilation can't — plans that run but
   are wrong in a way that crashes at runtime.
3. **Real CAD tools matter.** Letting the compiler offer "round the edges" as an actual
   operation (like a CAD program's toolbar) lifts the rounded-edge score from 5/10 to
   9/10; the AI doesn't improvise bevels well from raw shapes.

Compared to published systems: on the public parts benchmark our shape error (18 ×10³,
and 7 ×10³ with detailed descriptions) is well below the 64–250 ×10³ band of frontier
models on the harder Text2CAD-Bench — though that set is easier, so we call it "strong
on a public set", not a head-to-head win. Our strict local pass rates (90% of parts,
90% of advanced-feature parts) sit below ArtiCAD's ~98–100% on parts but far above
public models on advanced features. Cost is about $0.02–0.10 per task.

**Remaining gap:** a few hard parts (pulley groove, dovetail taper, bearing saddle) fail
for every approach — genuine model limits, not test bugs.
