<h2 align="center">Game2Sim: Scaling Long-Horizon Environments for Robot-Use Agents</h2>

<p align="center">
  <a href="https://game2sim.com/"><b>Project Page</b></a> ·
  <a href="https://game2sim.com/#watch"><b>Film</b></a> ·
  <a href="skills/game2sim/SKILL.md"><b>Skill</b></a> ·
  <a href="CATALOG.md"><b>53 Games</b></a> ·
  <a href="https://game2sim.com/progress/"><b>Progress</b></a> ·
  <a href="CONTRIBUTING.md"><b>Contribute</b></a> ·
  <a href="https://game2sim.com/qa/"><b>Q&amp;A</b></a> ·
  <b>Paper</b> (coming soon)
</p>

<p align="center">
  <a href="https://game2sim.com/"><img src="https://game2sim.com/card.jpg" width="100%" alt="Screenshots of video games on the left, a robot pushing a piano in a simulator on the right"></a>
</p>

Robot-use agents act in the physical world through a robot, as computer-use agents act through a screen. They need long tasks in many different worlds, and video games already have them. Game2Sim turns one game after another into a simulation environment. The game sets the task, and a robot does the work. We sort 53 games by the main ability they test, describe one procedure for turning a game into a benchmark, and work through a first example with ten levels adapted from R.E.P.O.

## One procedure, many environments

New games bring their own goals and rules. New levels bring new difficulties. New layouts come from a random seed, and these are some of them for one level of our first example. The [project page](https://game2sim.com/) opens with a short film of five levels through the eyes of the robot. It also has [one whole run](https://game2sim.com/#long), in which a script makes 258 tool calls.

<p align="center">
  <a href="https://game2sim.com/#scale"><img src="https://game2sim.com/media/v4-wall.webp" width="100%" alt="Dozens of house plans seen from above, each with its own rooms and furniture"></a>
</p>

## Open call for contributors and co-authors

**Turn your favorite video game into a robotics benchmark.**

We invite researchers and developers to build tasks for Game2Sim. **If your task is accepted, you are a co-author of the paper.** Only a task of basic manipulation counts half, and an excellent task earns more. Credit is counted in points, and reviewing the tasks of others earns points too. Round 1 closes on 14 January 2027 and has lower bars. Round 2 closes on 31 January. The [authorship policy](AUTHORSHIP.md) has the details.

The [catalog](CATALOG.md) has 53 games to choose from. The [progress board](https://game2sim.com/progress/) shows which of them are still free, who is building what, how far each task is, and the points.

1. **Claim.** Pick a game, or bring your own. Write down the rules of one part of it and choose three robots of different models, or one with a dexterous hand, which are the first two steps of the [Skill](skills/game2sim/SKILL.md). Then [propose this part](https://github.com/primorLee/Game2Sim/issues/new?template=propose-task.md), so that others see what you build. Several teams may build the same part, and the first to finish it gets it.
2. **Build.** Give your AI assistant a video of the level, and let it rebuild the level. The other steps of the Skill lead it to a tested task. A laptop is enough for many simulators, and you do not have to train a policy.
3. **Review.** Your AI goes through the [self-check](skills/game2sim/references/self-check.md), seven items on your own computer. Then open a pull request and fill in its form. GitHub plays your trials again by itself, an AI does the same check, and a reviewer decides. We aim to give a first answer within three days. The [review criteria](REVIEW.md) say how.
4. **Merge.** The task joins the repository with your names on it, and you join the authors of the next version of the paper.

The [contribution guide](CONTRIBUTING.md) goes through every step. If this is new to you, start with one of the [two starter ideas](STARTER_IDEAS.md).

## Where your level goes

Every level lives in this repository, in a folder of its own under [`tasks/`](tasks). [`repo-arctic-station`](tasks/repo-arctic-station) shows what a finished one looks like: its rules with their sources, the code for Isaac Lab, 64 trials, and [two](https://game2sim.com/film/arctic-win.mp4) [films](https://game2sim.com/film/arctic-lose.mp4). It is older than the newest rules, so it has only one robot and no self-check. GitHub refuses files over 100 MB, so large files go into a public dataset on Hugging Face, and the folder says how to download them.

| What | Where |
|---|---|
| Code, level settings, rules, plans, tests, and results | `tasks/<task-id>/`, in a pull request |
| 3D models, textures, scenes, and robot files | The same folder, as long as each file is below 10 MB. Larger ones go into your dataset |
| Videos | Your dataset or a video site, with links in the README of the task |

The guide has [the commands for large files](CONTRIBUTING.md#large-files).

## Use the Game2Sim Skill

The Skill works with Claude Code, Codex, and other assistants that read `SKILL.md` files. It is written for any game, any robot, and any physics simulator. Get the repository and start your assistant in it:

```bash
git clone --single-branch https://github.com/primorLee/Game2Sim.git
cd Game2Sim
```

If you want to contribute a task, clone your own fork, as the [contribution guide](CONTRIBUTING.md) shows. In Claude Code, we recommend [ultracode mode](https://code.claude.com/docs/en/workflows#let-claude-decide-with-ultracode), which you turn on with `/effort ultracode`. It takes longer and uses more tokens.

Then say what you want to build, and give your assistant a video of the level if you can, above all if it is Codex:

> Use the Game2Sim Skill to turn **the timed loading of furniture** in **Moving Out 2** into a robot task in **Isaac Lab**. Rebuild the level in **this video**.

You do not need a longer prompt, because it studies the level by itself. It takes you through eight steps: the rules, the robot, the physical actions, an original scene, the scoring, the plans that should win and lose, the tests, and the pull request. It stops three times to ask you. Then it helps you grow one level into many, with new layouts from random seeds and new levels with their own difficulties.

To use it in another project, copy the folder `skills/game2sim` to `.claude/skills/` for Claude Code or to `.agents/skills/` for Codex.

The [small example](examples/parcels-toy) needs no simulator and runs in seconds with Python alone:

```bash
python skills/game2sim/scripts/run_trials.py examples/parcels-toy --replay
python skills/game2sim/scripts/check_task.py examples/parcels-toy
```

On Ubuntu and macOS, write `python3`.

## What is in the repository

| | |
|---|---|
| [`skills/game2sim/`](skills/game2sim) | The Skill, with its reference pages, scripts, and the template of a task folder |
| [`tasks/`](tasks) | Accepted tasks. The first ten are levels of R.E.P.O. |
| [`examples/parcels-toy/`](examples/parcels-toy) | A small worked example without a simulator |
| [`CATALOG.md`](CATALOG.md) | 53 games, with the ability each one tests, a part to start with, and the robot we suggest |
| [`CONTRIBUTING.md`](CONTRIBUTING.md) | From the claim to the pull request |
| [`AUTHORSHIP.md`](AUTHORSHIP.md) | Credit and authorship |
| [`REVIEW.md`](REVIEW.md) | What we check before a merge |

So far only scripts have played our ten R.E.P.O. levels. All of them are in [`tasks/`](tasks).

## Contact

- **Questions about a game, a task, or the Skill:** look at the [questions and answers](https://game2sim.com/qa/) first, in English or Chinese, and [ask the rest in the discussions](https://github.com/primorLee/Game2Sim/discussions). Others can read the answer too.
- **Authorship and other private matters:** write to [lwz2077950009@outlook.com](mailto:lwz2077950009@outlook.com).
- **WeChat:** scan this code to add us.

<img src="https://game2sim.com/media/wechat.png" width="200" alt="WeChat code. Scan it to add us as a friend">

## License

Everything in this repository is released under the [Apache License 2.0](LICENSE). If you pass it on, pass on the [NOTICE](NOTICE) with it. Assets with other terms are listed in the `ASSETS.md` of their task.

Game images and icons belong to their rights holders and are shown to identify the games. Game2Sim is not affiliated with them. Tasks in this repository use original scenes and contain no files of the games.

## Authors

- **Wenzhen Li**, University of Macau
- **Haojian Huang**, The Hong Kong University of Science and Technology (Guangzhou) and The University of Hong Kong

Both lead the project and contributed equally.

## Citation

```bibtex
@misc{li2026game2sim,
  title  = {{Game2Sim}: Scaling Long-Horizon Environments for Robot-Use Agents},
  author = {Li, Wenzhen and Huang, Haojian},
  year   = {2026},
  month  = dec,
  note   = {Technical report},
  url    = {https://game2sim.com/}
}
```
