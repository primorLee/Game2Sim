# Memory service development

The prototype had an empty tray and separate EJECT and POST buttons. Following the maintainer's feedback, the active release now sits on a DIMM socket and the power key sits in a break in the front lip of the case. An actual slider obstructs lifting at one end. The arm presses the latch, moves the bad sleeve away and lets the retainer close over the selected spare.

A press on the release after the faulty module has been returned must never fire the power test. Both keys have separate event paths. Insertion and return require new support every tick so credit is revoked if the part moves. Tests distinguish a missing module, insufficient capacity, a raised retainer and a missed press.

A sleeve is much thicker than a bare DIMM. There is no force curve for a real connector. The motherboard detail makes the workspace recognizable, but electrical continuity and failure diagnosis are outside this experiment. The first evaluation seed served as a camera and controller example. Additional tests could vary the obstruction geometry independently.
