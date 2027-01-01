# One-handed sections at a contact station

## Rules

We use a full streak objective from Synth Riders in an original, silent apparatus. Sources consulted 2027-01-01 are the [developer overview](https://synthridersvr.com/synth-riders-mixed-reality-update/), [Virtual Grip review](https://virtual-grip.com/synth-riders-review-oculus-quest/), [PSVR player guide](https://www.reddit.com/r/PSVR/comments/p1k2e8/) and [gameplay summary](https://en.wikipedia.org/wiki/Synth_Riders). They cover different builds. No specific executable or track was tested.

| Event | Original mechanic and evidence | Robot rule and origin |
|---|---|---|
| Side target | Match a hand to its color, reviews | Correct hand presses its side pad for 40 ms. Own debounce. |
| Paired hold | Gold specials use both hands and rails require sustained tracking, guide and summary | Both pads compressed together for 250 ms. Own stationary split rail for G1 shoulder width. |
| Overhead obstacle | Avoid a wall with the head, developer and guide | Head center below 1.21 m during a 250 ms light curtain. Own midpoint between measured poses. |
| Special section | One hand for the whole green sequence, both reviews and summary | First contact commits a hand. Switching on the middle pad breaks the streak. Same count of eligible hands. |
| Failed contact | Misses break a streak, guide | Fail the full streak challenge on the first miss. A missed cue is a gameplay loss. |
| Loss of balance | No physical fall rule in VR | End on fall for robot safety. Own rule. |

## Kept, changed, left out

We keep side matching, sustained two-hand input, head clearance and the one-hand commitment. The player now touches spring-loaded switches. A switch needs 5 mm travel by hand contact. This own threshold rejects grazing. The source has moving targets in a song. Our eight original cues last 2.4 s each, allowing a measured 0.8 s outward motion, 0.8 s dwell and 0.8 s recovery. No source timeline is rescaled. We leave out audio, moving rails, spinning, multiplayer, health, hit grades and leaderboard points. No source art, chart or scene is used.

## Scoring, start, and end

Start standing with unpressed switches and zero streak. The source measure is consecutive notes caught, one per successful contact cue, seven possible. A cleared obstacle preserves the streak. The benchmark reports the percentage of all eight cues passed. Completion requires all cues. There is no overall speed bonus or source song timer. Failure events include hand_switch, wrong_hand, head_hit, fall and miss. Early policy return is abandonment. No extra timeout is imposed. There are no other characters.

The winning plan repeats the first special hand. The losing plan switches once. The shortcut stays tall under the light curtain. All three are hypotheses about rules, with zero runs in the commercial game.
