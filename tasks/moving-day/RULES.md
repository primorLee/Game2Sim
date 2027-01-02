# Rules

## Kept, changed, left out

This pilot uses original rules. The proposed game mapping and original-game evidence remain open.

## Scoring, start, and end

A long table needs both robots at opposite ends. A short table needs one. Reject duplicate assignments. Place all five tables before pulling the quilt together. Rank successful plans by elapsed simulation time. The final half-second presentation hold is excluded.

The local check requires each table centre within 25 mm of its assigned target, spatial velocity norm below 0.01 and absolute scalar quaternion component above 0.999.

All five tables and all robot crossings must use the central opening. Intersecting a wall, header or threshold invalidates the run. The 55 mm sill and dimensions are original benchmark choices. Travel to line up at the door and all empty returns count toward elapsed time.

## Bedding checks

Measure after release. Rasterize the union of projected quilt triangles on a 400 × 340 grid over the mattress excluding the pillows (x from 4.01 to 5.91 m, y from −0.841 to 0.841 m). All three vertices must be between 0.72 and 0.88 m high. Overlap counts once. Require at least 90% coverage.

The RMS height difference between each interior node and the mean of its four neighbours must be below 2 mm. The foot edge must span less than 40 mm in x across all 17 vertices. Total height variation must be below 30 mm and both free corners must reach x below 4.12 m. During pulling, maximum corner tracking error must remain below 40 mm. The folded starting state must fail the finish test.

## Game2Sim trials

The source score counts correctly placed tables plus one for a successfully spread quilt. A complete trial scores 1 / (1 + elapsed seconds) on the benchmark. Incomplete trials score zero. Disabling require_bedding waives only the quilt check. The same five placement checks remain in force. A route rejected before motion is not a successful wall crossing.

## Door width

All conditions for a seed share the same door and pickup positions. A long table stays attached to both robots through each pivot. The long axis must align with the direction of passage before a tandem crossing (absolute x component at least 0.999). Time spent turning, settling and waiting counts. Door contacts invalidate the trial. Short tables cross separately when the two lanes cannot fit.
