# Study desk development

The review asked for an actual robot and camera parity. The custom Cartesian stage and the TinyRenderer fallback were removed. The replacement is a fixed Franka Panda with the corresponding URDF visual meshes linked to the joint state. The full study is used by both camera observations and the film.

The first Panda run put three of five objects inside their outlines. Contact logs on seed 4201 showed the palm touching each outer rail during the last two pickups. The sketchbook and journal missed their intended centres by approximately 8 and 18 mm. Moving the guides 50 mm outward on both sides cleared the palm. The outlines and placement test stayed the same. Seeds 5 and 4201 were checked during this repair.

The lid has a 0.235 kg moving link with a 2.2 N passive brake. A control that moves above the handle leaves it closed. The final placed count is recomputed from live contact and geometry, so even previously accepted objects can lose credit. The scripts use exact reset positions. Future work could compare camera-only placement estimates against this upper bound. Independent review is pending.
