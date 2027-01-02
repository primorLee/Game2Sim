# Asset provenance

| Location | Asset and source | Creator | License | Use |
|---|---|---|---|---|
| downloads/ | [AGIBOT G2](https://docs.illeon.de/g2.html) | AGIBOT model via ILLEON | Simplified public browser URDF. No separate redistribution license verified. Download locally only | Import dual arms, fix fold position, approximate drive contacts and use the [Genie Sim arm color](https://github.com/AgibotTech/genie_sim/blob/203ecec41f3e40e4ab757e6a32d2689a64ef067e/source/agent2act/examples/urdf/G2_NO_GRIPPER.urdf) |
| downloads/ | [Dex3-1](https://github.com/unitreerobotics/unitree_ros/tree/247d4bb35c692b82bd83e39a9ef710d6747c9c53/robots/dexterous_hand_description) | Unitree Robotics | [BSD-3-Clause](env/UNITREE-LICENSE) | Both hands, light finish, simulated mounts and simplified pad contacts |
| env/art/ | Material scans credited below | Poly Haven contributors | [CC0](https://polyhaven.com/license) | Downsampled diffuse maps with baked relief |
| env/ and film.py | Scene, landscape, mechanisms, HUD, control targets | Task contributor | Apache-2.0 | Generated for this task |

[Manifest](env/models.json) lists every download with a SHA-256 digest. Run `python env/fetch.py` from this folder. Robot files and exported geometry stay local. Do not include them in the recording bundle. The simulated hand adapters are experimental. No vendor endorsement or physical compatibility is implied. The HUD uses host DejaVu Sans and Mono. There are no game files, soundtrack, copied characters or game textures.

## Surface maps

| Asset | Artist credits | Use |
|---|---|---|
| [Forest Ground 04](https://polyhaven.com/a/forest_ground_04) | Rob Tuytel, Rico Cilliers | Gravel path |
| [Rock Face 03](https://polyhaven.com/a/rock_face_03) | Dario Barresi, Rico Cilliers | Boulders and cliffs |
| [Aerial Rocks 04](https://polyhaven.com/a/aerial_rocks_04) | Rob Tuytel | Moss on the banks |
| [Rocky Terrain 02](https://polyhaven.com/a/rocky_terrain_02) | Amal Kumar | Alpine ground |

## Trial recordings

The [V8.1 archive](https://github.com/liu-ming-hua/Game2Sim/releases/tag/ridge-v8.1) stores the rendered films and state logs independently of the downloaded robot assets. Task-authored data and presentation are Apache-2.0. Third-party models retain the terms above. Use the following from the task folder to fetch all 16 winning runs for this robot. The ZIP names give the inclusive seed bounds.

```bash
mkdir -p recordings/v8.1-rtx
cd recordings/v8.1-rtx
base=https://github.com/liu-ming-hua/Game2Sim/releases/download/ridge-v8.1/
curl -fLO "${base}SHA256SUMS.txt"
for range in 00-03 04-07 08-11 12-15; do
    archive=g2-win-$range.zip
    curl -fLO "$base$archive"
    grep -F "  $archive" SHA256SUMS.txt | sha256sum -c - || exit 1
    python -m zipfile -e "$archive" .
done
```

Archive filenames carry a `g2-` prefix. To replay a downloaded log with the film tools, copy the desired file to the corresponding unprefixed name, for example `win-0.jsonl.gz`, in a clean recording directory.
