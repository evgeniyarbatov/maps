---
name: triage-paths
description: Decide which paths found by gpx-osm-missing-paths are worth drawing in OpenStreetMap. Use when asked what to map next or whether missing-path results are real.
argument-hint: "[fresh]"
---

1. With the argument `fresh`, or if no results exist yet, run `make run` with its output sent to a file. Otherwise use the existing results.
2. Run `make triage`. It ranks the candidates and separates those that follow a main road.
3. For the top 5 candidates, read `cluster_meta.json` in the cluster's folder and look in its `.osm` for nearby ways. Search that file instead of reading it whole. Look for:
   - **Shifted trace**: a mapped way runs parallel within about 25 m. Probably GPS error.
   - **Same run twice**: the source files look like one activity from two devices, so there is only one real trace.
   - **Private or indoor**: inside a building, mall, school or gated area.
   - **Real**: independent traces and no parallel way, ideally joining mapped ways at both ends.
4. For the main-road group, mention only roads with many traces. A sidewalk may be missing there; adding a `sidewalk` tag to the road is often enough.
5. Report a short table: bundle folder, verdict, reason, and what to check in JOSM. Say what you couldn't tell from the data.

Never edit or upload to OpenStreetMap; the mapper draws each path. The traces show where someone runs, so keep coordinates and file names out of commits, issues and web searches.

Arguments: $ARGUMENTS
