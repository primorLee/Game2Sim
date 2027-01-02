# Rules

Sources refer to the standard Crock Pot in Don't Starve Together, checked on 1 January 2027. The exact game build is unknown. There was no direct game replay. The [priority guide](https://minzap.com/dst/guides/dst-crock-pot-priority-explained) describes four portions and the order of recipe resolution. The [cooking guide](https://dontstarve.wiki.gg/wiki/Guides/Crock_Pot_Dishes) gives an independent check on monster portions and berry filler.

## Kept, changed, left out

|Event|Original|Here|Reason|
|---|---|---|---|
|Fill|Four ingredients per pot|Four occupied wells|Make each portion visible and independently movable|
|Start cooking|Choose to cook a full pot|Depress a spring switch|Physical counterpart|
|[Meatballs](https://nyxoo.com/wiki/dst/foods/meatballs/)|Priority −1, 15 s, 62.5 hunger|Same, positive meat within this pantry|No other ingredients that change the outcome|
|[Monster Lasagna](https://nyxoo.com/wiki/dst/foods/monsterlasagna/)|Two or more monster value, priority 10, 10 s, 37.5 hunger|Same, two monster portions|Overrides the fallback|
|[Fist Full of Jam](https://nyxoo.com/wiki/dst/foods/jammypreserves/)|Fruit without meat in this stock, priority 0, 10 s, 37.5 hunger|Same|Covers the all-berries alternative|
|Food value|Hunger restored on eating|Potential sum on completion, no eater|Keep game units without saturation|
|Committed portions|Consumed in cooking|Cups remain committed, disturbing a batch ends the job|Prevents physical reuse|
|Living world|Other recipes, survival, fighting, spoilage, character effects|Left out|Finite kitchen question|

## Scoring, start, and end

The stock is a design choice of two monster portions, one morsel and five berry portions. The design target is two Meatballs. Cook times use a factor of one. Full batches run independently. A four-berry batch can yield jam. An incomplete batch cannot start and has no score. Both pots ready ends the trial. Only two correct dishes complete the order. A separate 150 s simulation watchdog stops an unfinished trial. A finish at the limit counts before timeout.

## Causal checks

To produce two Meatballs, each pot must get one of the two monster portions. There are 2 × C(6,3) = 40 successful assignments out of C(8,4) = 70 when portions and pots are labelled. Four berries make jam. A pot with two monster portions qualifies for Monster Lasagna even though the meat condition also holds. Disabling `monster_recipe` for the counterfactual removes that competing recipe and leaves the four-portion requirement intact.

`incomplete_start` records a refused attempt to cook with too few portions. `batch_disturbed` terminates the run if the robot changes a committed batch. Neither earns credit for a new dish. With `four_slots` off, the shortcut's two three-portion batches can cook. Switching off only `watchdog` instead leaves them cold. In this extra test the script returns after a finite idle observation period without declaring a timeout.

## Physical events and design choices

All numbers below are our engineering choices. [Calibration](NOTES.md) gives the measurements behind the scale. The monster, morsel and berry samples weigh 75, 82 and 65 g. The cups are 44 mm cubes. Their wells have 94 mm pitch at a height of 80 mm. Each raised switch starts 114 mm above the table. An ingredient is a whole cup, and four cups form one dish. The serving display and the food in the four cups change when its timer expires.

- **Grasp and lift.** Finger contacts must be bilateral for 30 ms. The lift marker needs a centre above 135 mm. Losing bilateral contact for 20 ms ends the grasp. These are diagnostics. No joint attaches an item to the hand.
- **Placement.** Require bed support, no arm contact, centre within 19 mm on each axis of the well and height within 2.5 mm of the expected resting centre. The vertical cosine must exceed 0.985, translational speed stay below 14 mm/s and angular speed below 0.35 rad/s. All conditions must hold for 100 ms. One invalid sample cancels occupancy. Each item occupies at most one well.
- **Press.** The physical switch has 10 mm travel, a 520 N/m spring and 6 N·s/m damping. At 100 Hz, two successive samples must show at least 6 mm travel with finger contact. The release debounce is 20 ms. A hover or a falling item cannot press for credit.
- **End.** Falling below −60 mm terminates the trial (`fell_off_counter`) to prevent recovery from outside the workstation. There is no extra benchmark reward. The 150 s watchdog is well beyond the scripted completion time and separates an idle policy from a submitted loss. No source deadline was scaled.
