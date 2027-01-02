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
Everything here is static scenery. The task scene supplies the contact table.

The second edition uses an original stitched, gridded work mat and a procedural
woven shade texture on a continuous pleated shell. These are fixed background
surfaces. The tray and the curved fruit meshes are also original static trim.
None of these surfaces is manipulated or used for points.
