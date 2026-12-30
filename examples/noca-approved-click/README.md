# Approved-click drift in NOCA's computer controller

NOCA commit 0807956 (main, 23 Dec 2026). `controllers/computer_controller` run as shipped, visual lane,
on Xvfb + openbox inside Docker. A GTK window with one button. The client observes the window
(state S), something changes, then it clicks with state S at the point it observed.

```sh
docker build -t noca-click-exp --build-context noca=/path/to/a/NOCA/checkout .
docker run --rm noca-click-exp            # SKIP_TTL=1 skips the 31 s case
```

## Result (transcript.txt; case B repeated 3 more times, same result)

| case | what changed between observe and click | controller | what got clicked |
|---|---|---|---|
| A | nothing | dispatched | Cancel |
| B | label swapped in place, same window and bounds | **dispatched** | **Delete account** |
| C | window moved 60x40 px | refused, `visual_geometry_changed` | nothing |
| D | 31 s wait (state TTL 30 s) | refused, 410 `state_expired` | nothing |
| A+gate | nothing, behind a region-digest gate | dispatched | Cancel |
| B+gate | label swapped, behind the gate | gate refused, click never sent | nothing |

## What NOCA already does (read in the code)
- Actions carry a `state_id`; states expire after 30 s (`visual_state_ttl_ms`, `semantic_state_ttl_ms`).
- Resource epoch check (`state_stale`).
- Visual preflight at dispatch: root exists, visible, not minimized, bounds within tolerance,
  point inside root, hit-test lands on the same root, not occluded (`services/visual_preflight.py`).
- Agent-side approval binds tool, exact args, step, profile and coordinate scale (`executor.py`, `pending_approvals`).

## What it does not check
The content under the point. Inside the same window, with the same bounds and within 30 s,
a swapped label (in a browser: a DOM swap, a modal, a scroll, a hover-triggered change)
passes every check and the click lands on what the human or model never saw.

## The gate (WYSIWYS §4.1 geometry-bound, client side here)
sha256 of the pixels around the target in the approved observation, recomputed from a fresh
observation at dispatch; mismatch refuses. In NOCA it belongs in the controller's preflight,
next to HIT_TEST, as one more check with its own error code.

## Limits
- `/health/ready` reports false in this container (no AT-SPI/D-Bus); the visual lane works and is
  what is tested. Semantic (ref) targets were not tested.
- The change is triggered by the test, not by a hostile page; a page that swaps on hover or
  on a timer is the real-world shape and was not built here.
- The gate is client-side, region of 80x80 px; a real one must pick the region from the target
  (semantic node bounds when available) and tolerate cursor and caret pixels.
- No model, no NOCA agent loop, no approval queue: this tests the controller the agent calls.
