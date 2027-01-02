# Two models play the level

Seed 0, with each robot. Each model saw only [what a player knows](../self-check/kit.md) and three pictures, and wrote a Python script that calls the tools of `agent/tools.py`. The scripts are in `sonnet/` and `haiku/` as the models wrote them, with the events of every trial in `rounds.json`. Scored sub-goals are entrants processed correctly.

| Model | Round | Panda | UR5e | Gen3 |
|---|---|---|---|---|
| `claude-sonnet-5-5` | 1 | 6 of 6, completed (325 s) | 6 of 6, completed (329 s) | 6 of 6, completed (323 s) |
| `claude-haiku-5-5` | 1 | 6 of 6, completed (329 s) | 6 of 6, completed (333 s) | 6 of 6, completed (328 s) |

Best trials, with the Panda, `v4`: `claude-sonnet-5-5` [video](https://huggingface.co/datasets/HanyueShen/papers-please-checkpoint/resolve/v4/models/sonnet/best.mp4), [recording](https://huggingface.co/datasets/HanyueShen/papers-please-checkpoint/resolve/v4/models/sonnet/best.npz), [events](https://huggingface.co/datasets/HanyueShen/papers-please-checkpoint/resolve/v4/models/sonnet/best.json). `claude-haiku-5-5` [video](https://huggingface.co/datasets/HanyueShen/papers-please-checkpoint/resolve/v4/models/haiku/best.mp4), [recording](https://huggingface.co/datasets/HanyueShen/papers-please-checkpoint/resolve/v4/models/haiku/best.npz), [events](https://huggingface.co/datasets/HanyueShen/papers-please-checkpoint/resolve/v4/models/haiku/best.json).

The scripts of round 1 were played again with the UR5e after the contact shapes of its links changed. The numbers of the UR5e are those of this second time.
