# Step 1: Rules and goal

## Choose the part

A part of a game suits a robot when all three answers are yes.

| Question | Yes | No |
|---|---|---|
| If a person did it for real, would most of the time go to work with the hands, such as taking, carrying, cutting, assembling, wiping, or climbing? | Cooking, mining, loading a van | Fighting, driving, aiming, giving orders, playing cards |
| Does it matter how well the work is done? | A dropped dish has to be cooked again | Cards win the same way however they lie on the table |
| Is it still the same game without combat and without things nobody can do in reality? An action with a real counterpart may be replaced by it. | Building by remote control becomes building with tools | A puzzle that needs portals |

A whole game may fail while a part of it passes. A good part has its own outcome, comes back often, or has a progress measure that the game keeps. In Minecraft, the way from empty hands to an iron pickaxe ends with an advancement of the game.

Choose a part that also fits these:

- One round takes minutes, so many trials can run, and early choices change what can be reached later.
- It needs more than picking up and putting down: at least three other kinds of action. Look for tools, doors, levers, pouring, wiping, pushing, or holding something for a partner.
- It keeps what the game is known for. Write down what a fan would miss, and choose another part if that is the best thing about the game.
- It is a complete level, from its start to its end, with all its areas, or one whole round if the game has no levels.

## Study the level

Do this yourself. Do not ask the person for a long description. A video of the level is the best source. Look at one picture from every two seconds, and at more of them where the view changes or the player handles something. If nobody gave you a video, look for one.

List everything that the part has in the game, with one line each and the second of the video that shows it: its areas, its obstacles, the things that are used, its characters, its goals, and its mechanics. Ten to twenty lines are enough. Mark each one as kept, changed, or left out, with the reason. Put the list into `RULES.md`. Do this now, because a part that has lost what made it hard is difficult to fix later. Reviewers make the same list from the game and [count how much is kept](review.md#list-the-level).

## Find the rules

Go through the sources in this order. Note the link, the version of the game, and the date.

1. Play it and measure. Count frames of a recording, and use an object of known size as a ruler.
2. Pages and data that the developer publishes.
3. The wiki of the game.
4. Guides and videos.

- Check every number that decides the outcome against a second source.
- If two sources disagree, write down both, which one you took, and why.
- If there is no source, measure it from a video or mark it as your own choice.
- Do not unpack files of the game. If a site blocks automated reading, ask the person to open the page.

Rules that nobody writes down are easy to miss. Look for these:

- What happens at the limits, such as the smallest loss that counts, the highest score, or two events at the same moment
- Whether the clock runs while a menu is open. In Minecraft it runs while the inventory or a crafting table is open, and stops in the pause menu of a world for one player.
- What resets by itself and how fast, and what stays after a failure
- A short time without danger at the start or after a hit
- What changes with more players
- Which view the player has. It becomes the main camera of the robot and of the videos.

## Write each rule as an event and a change

| Game | When this happens | This changes | Number in the game |
|---|---|---|---|
| Minecraft | A block of stone breaks under a wooden pickaxe | One cobblestone drops | 1.15 s of mining |
| Minecraft | The same block breaks by hand | Nothing drops | 7.5 s of mining |
| Minecraft | Eight cobblestones lie in a ring on the 3 × 3 grid | They become a furnace | 8 |
| It Takes Two | The hammer hits the yellow button | The platform swings over the gap, then goes back unless a nail holds it | No guide we found gives the time, so measure it from a video |
| R.E.P.O. | An item is hit harder than it can take | It loses a part of its value | Differs between items |

The event must be something that physics can cause and a detector can see. "The player crafts a tool" is not an event. "Three planks and two sticks lie in the right cells" is one.

In the Source column of `RULES.md`, mark each number as **source**, **measured**, or **own choice**. If you change a number, keep both values and the reason. Ask the person before you change what a rule does.

## Name the ability

Ask which mistake leaves the player worse off. An action that occurs in a game is not always what the game tests. Overcooked has chopping, but a slow team loses its orders, so it tests time pressure.

| Ability | What goes wrong when it is missing | Losing plan | Winning plan |
|---|---|---|---|
| Time pressure | Orders expire, food spoils, customers leave | Handle one order at a time | Interleave several orders |
| Thinking ahead | No single move is wrong, but in the end no move is left | Take whatever is in sight | Plan a few moves, then take |
| Careful handling | Things are dented, spilled, or dropped, and it costs | Take the shortest way, grab and go | Secure the grasp, use a cart |
| Awareness of others | Someone watches, chases, competes, or undoes the work | Act as if nobody were there | Wait for an opening |
| Cooperation | One body cannot get through, whatever it does | Both go for the goal, and nobody holds or waits for the other | Two robots that help each other through |
| Long-horizon planning | Later steps need a tool, a key, or a device first | Do everything by hand | Make tools first |
| Understanding mechanisms | The game does not say how, and trying at random fails | Head for the exit, try things one by one | Work out the mechanism, then act |
| Basic manipulation | None of these. Working slowly is enough | Not needed | Finish the work |

Take the most important one. Write the two plans as concrete sentences for this level, such as "carry both parcels straight to the van" and "walk around the house with each parcel".

## Write the rules as code

`env/rules.py` holds a class `Game`. Events go in through `happen()`, time goes in through `tick()`, and the state comes out. It imports no simulator.

- One table `NUMBERS` with the value in the game, the value here, the unit, and the origin.
- One table `RULES` with the rules that can be switched off. The second check in step 7 needs this.
- Every event goes into the trace together with the score after it. Give each loss a reason in words.
- One test per row of `RULES.md`, in `tests/test_rules.py`. Run the tests with `python -m unittest` in the task folder.

Then play both plans by the rules alone, with ideal movements and the times of the game. If the winning plan loses here, or the losing plan wins, a rule or a number is wrong. Fix it now, while nothing else can be the cause.

If no source gives the times, use your own for now, and play this again at the end of step 3 with the times you measured with the robot. If the plans need a map, write a small world of moving points in a file of its own, such as `env/flat.py`. Give the points the same skills as the robot, so that the same plans run on both. The scan of the layouts can use it too.

## Done when

- [ ] Every rule has a number, a unit, and an origin.
- [ ] Scoring, start, end, other characters, and forbidden actions are written down.
- [ ] The ability and both plans are written as sentences.
- [ ] The tests of the rules pass, and both plans end as they do in the game.
- [ ] You wrote down what you could not find out.
