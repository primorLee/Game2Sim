# Rules of Among Us, among-us-reactor-meltdown-tiago

These are the rules of [`among-us-reactor-meltdown`](../among-us-reactor-meltdown/RULES.md). Nothing in the scene, the rules, or the numbers changed for TIAGo. It drives at 0.3 m/s like Stretch 3, although it could drive at 1 m/s, so the same factor of 2.5 holds for both.

Two crewmates work through their tasks on a spaceship. One of the two others on board is an impostor who gets rid of anybody it meets alone, so the crewmates stay side by side. In the middle of the shift the impostor sabotages the reactor. Then two hand scanners, which are far apart, have to be held at the same time, and the crewmates have to split up. The round ends when all tasks are done and the reactor is saved, when a crewmate is caught, or when the reactor melts down.

## Rules

**Source** means that a linked page says it, and **own choice** that the game leaves the number to the host or that we found none. The numbers stand in `env/rules.py`. All times of the game are multiplied by 2.5, because the robot is slower than a crewmate. This factor is an own choice until both are measured.

The tested rule is `impostor`. When the trials switch it off, the impostor does the same things, and nothing happens to the crew.

| Rule | When this happens | This changes | Number in the game | Source | Number here | Why it differs |
|---|---|---|---|---|---|---|
| `impostor` | The impostor is close to a crew robot, and no third robot sees that robot | The crew robot is switched off, and the crew has lost | The range is short, medium, or long. The host chooses | **source**: [Kill][kill], [Options][options]. **own choice** for our numbers | Closer than 1.2 m for 1 s | All robots are equally fast, and one that follows another stays about 1.1 m behind. With 0.95 m, nobody who walks was ever caught |
| `quiet` | The round starts | The impostor catches nobody for a while | A cooldown of 10 to 60 s, which the host sets | **source**: [Kill][kill], [Options][options]. **own choice** for our number | 15 s | The crew needs time to leave the mess hall |
| `seen` | Another robot is near enough, with no wall in between | It counts as a witness | Walls block the view. The host sets how far players see | **source** for the walls: [Vision][vision]. **own choice** for the distance | 6 m | It covers the hall with the two scanners |
| `sabotage` | The impostor sabotages the reactor | The countdown starts | Whenever it likes, with a cooldown | **own choice** | Once, 45 to 70 s after the start, drawn from the seed | One alarm is enough to force the decision |
| `countdown` | The time is up | The reactor melts down, and the crew has lost | 30 s on The Skeld | **source**: [Reactor Meltdown][reactor] | 75 s | Times 2.5 |
| `two_hands` | Both hand scanners are held at the same time | The reactor is saved | 2 scanners, 2 players | **source**: [Reactor Meltdown][reactor] | 2 | |
| `card` | The card is pulled through the whole reader | The task is done | Too fast and too slow are refused | **source**: [Swipe Card][card]. No page gives the limits | 0.06 to 0.18 m/s over 18 cm | **own choice**, around the 0.12 m/s of the plan |
| `buttons` | The buttons are pressed in order | The task is done. A wrong one starts it over | 10 numbers in ascending order | **source**: [Unlock Manifolds][buttons] | 3 buttons | Ten would only repeat the same action |
| `breaker` | The lever is pulled down by more than 45° | The task is done | The game has several tasks with power, and none is exactly this one | **own choice** | 45° | It stands for the work in Electrical |
| `garbage` | The lever is held down | The task is done | Hold the lever until the chute is empty | **source**: [Empty Garbage][garbage]. No page gives the time | 3 s | **own choice** |
| `win` | All tasks are done and the reactor is saved | The crew has won | All tasks of the crew are done | **source**: [official page][official] | 4 tasks | The reactor also counts, because the alarm comes in every round |

## Kept, changed, left out

| Mechanic of the game | Kept, changed, or left out | Reason |
|---|---|---|
| Staying in a group is safe, and being alone is not | Kept | It is half of the decision |
| Two people at two scanners | Kept | It is the other half |
| No talking while working | Kept. The two crew robots exchange no message | Living players can only use the [chat][chat] in the lobby and in meetings |
| Nobody knows who the impostor is | Kept. A policy is not told, and the seed decides it | |
| The impostor pretends to work | Changed. Both others walk around and stand still for a while | They do no task by hand |
| Killing | Changed. The robot is switched off | Combat is left out |
| Tasks on a small screen | Changed. Card, buttons, and levers are real and moved by hand | This is the work of the robot |
| The map | Changed. Two rooms and two halls of our own | The Skeld is much larger, and its artwork belongs to its makers |
| Who does which task | Changed. In the game everybody has a list of their own. Here the crew shares four tasks | Otherwise there is no reason to share out the rooms |
| Meetings, votes, reports, vents, lights, doors, oxygen, cooldowns, ghosts | Left out | They need speech or a button, and not hands |

## Scoring, start, and end

- Score of the game: none for a round. The game has a bar that shows how many tasks are done.
- Benchmark score: 1 for each of the four tasks, and 1 for the reactor, so 5 in all.
- Start of a level: all four robots stand in the mess hall. The seed draws their places, the places of the tasks and scanners, the impostor, and the time of the alarm.
- The level is completed when: all four tasks are done and the reactor is saved.
- The level is lost when: a crew robot is caught, or the reactor melts down.
- Time limit: only the countdown of the reactor, which the game has. A trial that is still going after 300 s is stopped. We added that.

## Other characters

Green and yellow walk between seven places and stand there for 4 to 9 s. They drive as fast as the crew, give way to it at the doors, and see 6 m far, but not through walls.

One of them is the impostor. From 10 s after the start, it follows the closest crew robot that nobody else sees. If somebody sees the two of them, it takes the other crew robot after 6 s, or gives up after 14 s. It knows where everybody is, which a player would not.

## What the player cannot do

Nothing is listed under `prohibited_events`. The shortcut that we looked for is one robot doing all the work. It fails because one robot cannot hold two scanners that are 6 m apart. In most rounds the impostor catches one of the two before that. We did not try to wedge a scanner, because no loose object is in the scene.

## Plans

None of these plans was played in the original game.

| Plan | What it does | Result in the game | Rounds played |
|---|---|---|---|
| Winning, `together` | Both work side by side in one room after the other. At the alarm, red takes the upper scanner and blue the lower one | Not played | 0 |
| Losing, `apart` | Each robot takes one room, to save time. At the alarm, both go to the scanners in the same way | Not played | 0 |
| Shortcut, `alone` | Red does everything, and blue stays at the start | Not played | 0 |
| Extra test, `always_together` | Like the winning plan, but both go to the same scanner | Not played | 0 |

## Not found, or sources disagree

- The limits of the card reader and the time for the garbage lever. We chose them.
- The distance of a kill in meters, and how fast a crewmate is in robot terms. So the factor of 2.5 is not measured.
- The sources are the official page of the game and the Among Us Wiki. They were read through a web search on 1 January 2027. Liangqi Yuan also opened the page on the reactor.

[official]: https://www.innersloth.com/games/among-us/
[reactor]: https://among-us.fandom.com/wiki/Reactor_Meltdown
[kill]: https://among-us.fandom.com/wiki/Kill
[options]: https://among-us.fandom.com/wiki/Options
[vision]: https://among-us.fandom.com/wiki/Vision
[card]: https://among-us.fandom.com/wiki/Swipe_Card
[buttons]: https://among-us.fandom.com/wiki/Unlock_Manifolds
[garbage]: https://among-us.fandom.com/wiki/Empty_Garbage
[chat]: https://among-us.fandom.com/wiki/Chat
