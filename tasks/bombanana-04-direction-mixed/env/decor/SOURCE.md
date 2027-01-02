# Interior materials

The geometry and the felt, ash, enamel, ruler, pegboard, tread plate and service
plate textures are original work for this benchmark, distributed under the
repository's Apache-2.0 license. The two printed plates use rasterized DIN
Alternate numerals and lettering. No font files are distributed.

The optional view outside the windows, `montorfano.png`, is a tone-mapped,
reprojected copy of Andreas Mischok's [Montorfano](https://polyhaven.com/a/montorfano)
from Poly Haven ([CC0 1.0](https://polyhaven.com/license)). Source file
[2K HDR](https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/2k/montorfano_2k.hdr).
Asset conversion only, before scene compilation:

```sh
ffmpeg -i montorfano_2k.hdr -vf 'exposure=exposure=1.6,tonemap=tonemap=reinhard:param=0.5:desat=0:peak=22,format=gbrp,v360=input=equirect:output=c3x2:yaw=2:pitch=-4:w=1152:h=768,format=rgb24' -frames:v 1 montorfano.png
```

The skybox is sampled in the same live MuJoCo pass as the room and arms.

The grid and woven textures are original. The work surface is printed
on a rigid laminate. The woven material is mapped to the seven separately
hinged panels of each shade. The fixed tray and free, segmented fruit are
generated in `props.py`. Their geometry participates in the physics simulation.
The two grayscale reference crops show the closed-case handle and rim
in the operator's wrist camera, without any clue or manual.
The observer's `bezel.png` is the 46 × 69 pixel rim crop from
the mobile robot's first open-panel image at the commissioning viewpoint.
Only a narrow section of the case is used for edge correlation. The separate
lamp observation supplies the actual color after the robot approaches again.
