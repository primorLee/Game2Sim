# Design and measurement log

## What is measured

A script that knows the state can choose between two valid ordering rules. A palette-based script makes a different choice with the same transfer skill. For every paired seed, switching off the ordering check leaves the palette trajectory unchanged and flips the decision. The shortcut moves the same book through all bays. At seed 1000 the deliberately faulty cumulative detector accepts that shortcut for 58.333 points. The idle policy reaches the 60 s simulation cap with zero points.

[Physical audit](results/physical-audit.csv) covers 64 complete arrangements across four plans. The audit also checks the 16 shortcut runs. All 64 arrangements show bilateral contact with all six books above a center height of 100 mm. Worst single-axis final center error was 0.179 mm. A height-only evaluator would reject all 16 valid thickness arrangements by design. This is a constructed test of evaluator coverage. It cannot estimate the frequency of false rejection in real play.

## Robot model

The [ROSbot 2R specifications](https://husarion.com/manuals/rosbot/) informed a custom chassis. Bare mass is 2.45 kg including four wheels. Wheelbase is 106 mm, wheel diameter 90 mm and tire-to-tire width 233 mm. The mast, ballast, arm and clamp add 2.30 kg. Four velocity servos approximate a linear torque envelope from 0.28 Nm at stall to zero at 18.85 rad/s. There is no translational motor. The yaw controller adjusts differential wheel speeds using ideal simulation feedback. The test suite checks the effect of losing traction.

The arm moves along the bench with the base over ±335 mm. Reach is ±145 mm, with an independent vertical slide. The lift compensates for the moving mechanism's weight. The [2F-85 specifications](https://blog.robotiq.com/hubfs/support-files/2F-85_2F-140_UR_PDF_2026-03-17.pdf#page=125) provide a size and speed comparison. Our jaws have 85 mm full opening, 74 mm nominal approach opening and a 22 N actuator limit each. The transfer checks both pads for at least 1 N after grasp and after lift. Contacts can slip. Transient forces may exceed actuator limits. Peak trajectory commands are 0.40, 0.34, 0.30 and 0.12 m/s for base, reach, lift and each finger. Nominal friction coefficients vary from 0.85 to 1.15 at the tires and 1.1 to 1.6 at the pads.

Physics steps at 2 ms, control and bay checks at 10 ms, recording at 50 ms plus observations and terminal states. In the 16 height and 32 two-capture runs, 974 of 41,336 records show three wheel contacts. The rest show four. Peak sampled tilt was 0.00711 degrees and lateral deviation 0.392 mm. Peak loaded speed was 0.4042 m/s. Contacts denote detected geometry intersections within solver tolerances. The counts do not measure load balance or continuous ground contact. Hardware calibration, full self-collision coverage, rough ground and turning remain untested.

## What the camera experiment adds

[Layout scan](results/layouts.csv) covers development seeds 1000–1159. The main paired trials use regression seeds 0–15. Camera regression seeds 200–215 retain previous layouts. Seeds 300–315 use four additional mat colors, absolute roll of 6–9 degrees, light multipliers 0.54 or 1.19 and stronger color casts. Normal ranges are ±5 degrees and 0.63–1.12. Camera position, field of view, density and contact parameters also vary. All groups use the same six bindings, size inventory and structured workbench. There is no training or rule discovery.

The agent locates four posts in RGB and maps the spine plane to image coordinates. It measures symmetric foil bands, fits one of each known length, and estimates lateral centers from edges. The survey camera is fixed within a trial. Parking the arm on opposite sides exposes different halves of the workbench. No book ID, object pose or answer enters that detector.

[Perception audit](results/vision.csv) reconstructs the two observation frames. The earlier fixed-calibration threshold method at 480 × 360 recovered zero complete strict orders on the new perspective images. Calibration, resolution and method all changed, so this comparison cannot isolate an algorithmic gain. At 960 × 720 the registered detector ranks all 32 correctly with either one or two captures. Median worst per-trial pickup error falls from 4.75 mm to 1 mm. Errors are maxima over x and y across six books.

[Physical comparison](results/diagnostics.csv) uses the same seeds and transfer controller. One capture completes 25/32 at 42.36 s on average. Two complete 32/32 at 44.35 s. These are simulated times for all attempts including failures. The second observation requires extra motion and changes the starting pose for pickup. Seven one-capture attempts fail at seeds 200, 207, 208, 307, 311, 312 and 314. Each lifts all six books and settles five. The missed target errors range from 9.812 to 11.913 mm against a 9 mm tolerance. Use all_books_target_axis_mm to include uncredited objects. The small, constrained sample supports conclusions only for this setup.

## Development and reproduction

Early revisions used a slide, then guided wheels. A speed vector omitted one jaw and the wrist camera initially missed the gripper. Corrected before the reported trials. An arm occlusion in the perspective view motivated two captures. The accepted workbench sample uses wood, dark green felt and cloth bindings. Color variants test sensitivity to the background. The camera outside the bench is for video only.

Tested on an Apple M5 Pro with Python 3.12.13. One seed-0 win took about 2.1 s of wall time after setup. The clean local replay used the repository's .github/replay.py. No remote CI, independent review or original-game comparison is claimed. Core tests run without simulator packages and skip physics and image tests in that case.
