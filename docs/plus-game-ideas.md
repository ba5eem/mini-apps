# 500 ideas for new Plus games

The 60 marked ✅ are built and in the library, under Games, Puzzles and Brain. The first ten came out as Plus games in colour codes, but on 22 December 2026 the owner could open only Hill Rider on a phone, so each was rebuilt under 2 KB with an ordinary black-and-white code. All ten of those open. The next 50 were made small from the start and have not been opened on a phone yet. Of the starred ideas, only Breath Balloon is left. **Build new games that way first**: a colour code near 105 squares can't be counted on. The rest are ideas only. They were checked by hand against the names and descriptions of the games in `apps/catalog.json` in December 2026. Some share a theme with an existing game, but each plays differently.

- ★ marks the 61 to build first: rules people already know, and enough depth to come back to.
- † marks the 43 most likely to go over the size limit, because of word lists, a computer opponent, real physics or many parts. A smaller version may still fit.

## What a Plus game has to fit

- About 2.9 KB packed, so its colour code stays within 105 squares (`WIDEST` in `tools/build-site.js`). That width is no promise that a phone will read it.
- A new game goes in `apps/color/<id>.html` and doesn't need a small version. Only a bigger version of a library game is called `<id>-plus.html`.
- The marks and the fit are judgements. The only real test is to build one and pack it.

## Arcade action

1. ★ **Tomb Lizard** ✅: Eat every dot in a tomb maze while the flood rises behind you.
2. ★ **Rock Splitter** ✅: Spin and thrust among drifting rocks that break into smaller, faster ones.
3. ★ **Bug Column** ✅: A long bug winds down through the mushrooms. Each hit splits it in two.
4. **Beam Fence**: Draw lines to cut off the field without touching the bouncing sparks.
5. **Tunnel Digger**: Dig through soil, drop boulders on the moles chasing you.
6. **Barrel Tower**: Climb girders and ladders while barrels roll down at you.
7. ★ **Swoop Birds** ✅: Diving birds peel off in loops. Let one steal your ship, win it back, fly two at once.
8. **Tube Shooter**: Run round the rim of a well and shoot what climbs out.
9. **Bubble Trap**: Trap monsters in bubbles, then pop them in one go for a chain.
10. **Tank Yard**: Drive a tank through breakable walls and guard your flag.
11. **City Shield**: Missiles rain on six cities. Tap to burst them, and aim ahead.
12. **Bomb Alley**: Lay bombs in a crate maze, get clear, and collect bigger blasts.
13. **Rope Bomber**: Swing over the target on a rope and let go at the right moment.
14. **Joust Birds**: Flap a riding bird. Whoever is higher at the bump wins.
15. **Cavern Copter**: Fly into a cave, land beside stranded miners and carry them out four at a time.
16. **Whirl Saw**: Your spinning blade flies out and returns. Cut on both trips.
17. **Laser Lanes**: Three lanes of robots, one gun, limited heat.
18. **Split Shot**: Bouncing balls halve each time you hit them. Clear the room.
19. **Ghost Lamp**: Ghosts freeze in your lamp light and creep in the dark.
20. **Magnet Tank**: Catch enemy shells on a magnet and fling them back.
21. ★ **One Bullet** ✅: A single bullet that bounces. Clear every bandit, then fetch it.
22. **Parry**: Tap exactly as each arrow lands to send it home.
23. **Last Light**: Survive a minute of growing swarms with a weapon that fires itself.
24. **Hydra**: Every head you cut grows two unless you burn the neck in time.
25. **Meteor Bat**: Hit falling meteors back at the ship that throws them.

## Endless runners and climbers

26. ★ **Four Walls** ✅: Run inside a square tunnel and jump to any side of it.
27. ★ **Rooftop Dash** ✅: Jump, slide and roll across a skyline that crumbles behind you.
28. **Temple Turns**: Swipe left or right at each corner with the idol's guard at your back.
29. **Mine Cart**: Lean, duck and jump a cart over broken rails.
30. **Two Lanes, Two Cars**: Steer a car with each thumb. Take circles, miss squares.
31. **Stairs Down**: Fall floor to floor while the spiked ceiling comes for you.
32. **Helix Fall**: Turn the tower so the ball drops through the gaps.
33. **Lava Climb**: Wall jump up a shaft with lava rising below.
34. **Cloud Kitchen Run**: Run the counters, grab the order in the right sequence.
35. **Sled Dogs**: Keep a dog team together through trees and ice.
36. **Broom Flight**: Fly a broom between spires, dipping low for candles.
37. **Shadow Runner**: Only your shadow can touch the platforms. The sun keeps moving.
38. **Echo Runner**: Your last run chases you, so never take the same line twice.
39. ★ **Loop Runner** ✅: Run round a tiny planet that adds a new obstacle on every lap.
40. **Tide Runner**: Dash down the beach between waves for shells.
41. **Train Hopper**: Hop wagon to wagon and duck the tunnels.
42. **Beanstalk**: Climb leaf by leaf while the giant shakes the stem.
43. **Wall Ball Climb**: Fling a sticky ball from wall to wall, always up.
44. **Elevator Rush**: Time your jumps between lifts going up and down.
45. **River Raft**: Steer a raft down rapids and pick up castaways.
46. **Chimney Sweep**: Brace, push and slide past soot and nests.
47. **Dream Runner**: Doors swap gravity, speed or size, and you see only one ahead.
48. **Bike Messenger**: Weave through traffic and throw parcels at the right doors.
49. **Ski Slalom**: Carve through the gates. Miss three and the run ends.
50. **Night Bus**: Drive the last bus: stop smoothly at each lit stop.

## Falling, stacking and matching

51. ★ **Gem Swap** ✅: Swap neighbors to match three, with chains and four-in-a-row bombs.
52. ★ **Pair Drop** ✅: Colored pairs fall into a well. Match four and set off chains.
53. ★ **Fruit Merge** ✅: Drop fruit into a jar. Two the same become the next size up.
54. ★ **Block Fit** ✅: Place three shapes at a time on an 8 by 8 board and clear lines.
55. **Germ Well**: Drop two-color pills to line up with the germs and clear them.
56. **Color Columns**: Three-gem columns fall. Reorder them on the way down.
57. **Sand Blocks**: Blocks land and crumble into sand. Join one color wall to wall.
58. **Hexa Stack**: Stack colored tiles on hexagons. Tops that match move together.
59. **Word Drop** †: Letters fall. Trace a word before the pile reaches the top.
60. **Sum Drop**: Numbered balls fall. Clear any touching group that adds to ten.
61. **Balance Stack**: Stack odd shapes on a beam that tips.
62. **Ring Blocks**: Blocks fall inward from four sides to a turning core.
63. **Tile Triples**: Pick tiles from a pile into a tray of seven. Three alike vanish.
64. **Bubble Drop**: Pop groups of two or more. The board falls and closes up.
65. **Chain Burst**: One tap sets off one bubble. Catch as many as you can in the blast.
66. **Cube Crush**: Blow up colored blocks. Bigger groups make rockets and bombs.
67. **Seven Up**: Discs marked 1 to 7 burst when the row is as long as their number.
68. **Twin Wells**: Two wells, one piece. Each move happens in both.
69. **Color Pour Rush**: Pour matching drinks before the queue loses patience.
70. **Ice Blocks**: Matched pieces melt their neighbors. Clear the ice before it spreads.
71. **Threes and Twos**: Slide cards: ones join twos, then only equals join.
72. **Hex Doubles**: Merge equal tiles on a six-way honeycomb.
73. **Rising Stack**: Rows push up from below. Swap sideways to keep them clear.
74. **Bag Packer**: Fit falling groceries into the bag. Eggs go on top.
75. **Totem**: Stack faces in the order the tribe calls out, faster each time.

## Racing and driving

76. ★ **Top-Down Grand Prix** ✅: Three laps, skid marks, and a ghost of your best lap.
77. ★ **Drift Circuit** ✅: One button: hold to drift, let go to boost out of it.
78. **Micro Racers**: Tiny cars on a breakfast table, with crumbs and spilled milk.
79. ★ **Hill Rider** ✅: Gas and brake over hills without flipping, before the fuel runs out.
80. **Moto Trials**: Balance a bike over logs, ramps and tires.
81. **Drag Strip**: Launch on green and shift in the narrow band.
82. **Parking Jam**: Slide cars out in the right order, with nobody scratched.
83. **Valet**: Park real cars, reverse gear included, against the clock.
84. **Taxi Dash**: Pick up, drop off, find shortcuts, and earn bigger tips.
85. **Police Chase**: Shake the patrol cars by making them crash into each other.
86. **Hover Slalom**: A hovercraft that keeps sliding after you turn.
87. **Boat Race**: Race buoys in waves that shove you sideways.
88. **Kart Shells**: Kart laps with banana skins, boosts and three rivals.
89. **Speed Trap**: Hit the exact speed at each sign, not over and not under.
90. **Trailer Reverse**: Back a trailer into the bay. It turns the wrong way, always.
91. **Snow Rally**: Read the co-driver's arrows and set up each corner early.
92. **Ambulance**: Fast and smooth: every bump costs the patient.
93. **Harvester**: Mow the field in the fewest passes with a wide turning circle.
94. **Bobsled**: Hold the line on ice walls. Too high and you roll.
95. **Slot Cars**: Only a throttle. Fly off if you take the bend too fast.
96. **Truck Convoy**: Your truck leads and the convoy copies you a second later.
97. **Tow Truck**: Hook stranded cars and drag the swinging load home.
98. **Rocket Sled**: Boost across salt flats and brake before the cliff.
99. **Rickshaw Rush**: Carry riders through a crowded market without spilling them.
100. **Jeepney Run**: Pick up riders, make change, and keep your place on the route.

## Sports

101. ★ **Penalty Shootout** ✅: Swipe a curving shot, then dive to save the reply.
102. ★ **Hoops** ✅: Arc shots from moving spots, with streaks that set the net on fire.
103. **Home Run Derby**: Read fast, slow and curve pitches and swing.
104. **Tennis Rally**: Time your swing and place the ball where they aren't.
105. **Water Polo**: Tread water, pass, and lob it over the keeper.
106. **Golf Nine**: Nine holes with wind, clubs, sand and water.
107. ★ **Eight-Ball** † ✅: Pool against the phone, with a guide line and real angles.
108. **Snooker Break** †: Red, color, red, color. How big a break?
109. **Boxing**: Read the shoulder, dodge left or right, then counter.
110. **Sumo Stance**: Lean, push and sidestep at the ring's edge.
111. **Free Kick**: Bend it round a wall that jumps.
112. **Field Goal**: Swing meter, wind and a longer kick each time.
113. **Touchdown Dash**: Swerve, spin and stiff-arm down the field.
114. **Cricket Over**: Six balls, one target, and gaps in the field to find.
115. **Volleyball Duel**: Bump, set and spike, one on one.
116. **Badminton**: Clear, drop or smash, and get back to the middle.
117. **Sepak Kick**: Keep a rattan ball up with feet, knees and head.
118. **Hurdles**: Two-thumb sprint rhythm with a jump on every third beat.
119. **Long Jump**: Build speed, hit the board, choose your angle.
120. **Javelin**: Run, angle, release, against your own marks on the grass.
121. **Rowing Eight**: Hold the stroke rate as the crew tires.
122. **Swim Meet**: Stroke in rhythm, breathe in time, nail the turn.
123. **Ski Jump**: Crouch, leap, hold the lean, land with bent knees.
124. **Fencing**: Advance, lunge, parry. First to five touches.
125. **Bocce**: Roll closest to the little ball, or knock it away.

## Strategy and defense

126. ★ **Path Towers** ✅: Tower defense where your towers shape the path the enemy takes.
127. ★ **Lane Defense** ✅: Plant five kinds of defenders in lanes and hold off the march.
128. ★ **Island Kingdom** ✅: Twenty turns to grow a village: farm, fish, build, defend.
129. **Hex Conquest**: Take land hex by hex and cut rival kingdoms in two.
130. **Dice Territory**: Roll your stack against the neighbor's and join your lands.
131. ★ **Rogue Tactics** ✅: Move, push and hit on a 6 by 6 board, seeing every enemy's next move.
132. **Planet Swarm**: Send ships from planet to planet and overrun the galaxy.
133. **Line Siege**: Push your army up a line, choosing which unit comes next.
134. **Harbor Blockade**: Place ships to stop every smuggler's route.
135. **Castle Builder**: Build walls by day and hold them by night.
136. **Cannon Fort**: Patch the wall with odd shapes, then fire on the fleet.
137. **Ant Colony**: Split workers, soldiers and scouts, and dig rooms.
138. **Fire Break**: Cut trees to stop a wildfire. The wind changes every turn.
139. **Virus Hunt**: Move between cities, treat outbreaks, find four cures.
140. **Supply Line**: Keep three outposts fed with two trucks.
141. **Pirate Captain**: Trade, fight, bury gold and keep the crew happy.
142. **Tiny Civ** †: One city, ten eras, one choice each turn.
143. **Spy Ring**: Move agents unseen and work out who is the double.
144. **Dam Keeper**: Open and shut gates to save three towns from the flood.
145. **Wall Runner**: You and the rival take turns: move, or place a wall.
146. **Trench Lines**: Hidden moves, both at once. Guess where they'll go.
147. **Siege Tower**: Pick the wall section, then ladders, ram or tunnel.
148. **Mech Duel**: Program five moves, then watch both robots carry them out.
149. **Goblin Bank**: You run the dungeon. Set traps to stop the heroes.
150. **Beaver Works**: Shift the river with logs so every field gets water.

## Roguelike and adventure

151. ★ **Pocket Dungeon** ✅: New floors every time, swords, potions, and one life.
152. ★ **Dungeon Cards** ✅: Move a hero card on a 3 by 3 grid. Everything you touch, you fight or keep.
153. ★ **Dice Knight** ✅: Roll five dice, assign them to attack, block or heal.
154. ★ **Deck Climber** † ✅: Build a small deck fight by fight and climb to the boss.
155. **Slime Quest**: A slime that takes the shape of what it eats.
156. **Torch Bearer**: A cave where light is your health.
157. **Four Keys**: Find four keys in the dark while something walks about.
158. **Treasure Dive**: Go deeper for better loot, but save air for the way back.
159. **Salt Caravan**: Water, camels and sandstorms: cross in thirty days.
160. **Sword Upgrade**: Tap to strengthen the blade or sell it before it breaks.
161. **Lost Temple**: Rooms of plates, darts and spinning floors.
162. **Bounty Board**: Pick a monster, buy for it, hunt it.
163. **Escape Pod**: Six rooms, five minutes of air and a broken ship.
164. **Island Castaway**: Find food, build a raft and leave before the storms.
165. **Wizard's Tower**: Combine two of six elements to cast. Find every pair.
166. **Vampire Hunt**: Travel by day, and be behind a locked door by night.
167. **Mole King**: Dig for ore, sell it, dig deeper with better claws.
168. **Thief**: Sneak past sight cones, take the gem, get out.
169. **Ship Graveyard**: Board wrecks, take parts, leave before they blow.
170. **Monster Tamer** †: Catch, train and trade types in a ten-fight league.
171. **Potion Run**: Three unknown potions. Drink, throw or save?
172. **The Long Stair**: Each floor offers two doors and a hint about one.
173. **Arctic Trek**: Pull a sled, ration food and choose the ice or the ridge.
174. **Clockwork Maze**: The maze moves one step whenever you do.
175. **Zombie Mall**: Board up shops, search for supplies, last seven nights.

## Shoot, aim and throw

176. ★ **Falling Forts** † ✅: Fling stones at forts that really fall down.
177. **Worm Squad** †: Teams of four take turns with wind, craters and odd weapons.
178. **Sniper's Breath**: Hold your breath, allow for wind, one shot.
179. ★ **Peg Shot** ✅: Fire a ball through pegs and clear all the orange ones.
180. **Crossbow Keep**: Load, turn and loose at climbers on a castle wall.
181. **Axe Throw**: Judge the spins so the blade lands first.
182. **Clay Pigeons**: Two clays, two shells, new angles each round.
183. **Shuriken Rain**: Slice paper lanterns with one curving throw.
184. **Harpoon**: Lead the fish, reel it in, don't snap the line.
185. **Water Balloon Fight**: Lob over fences and duck the ones coming back.
186. **Paper Toss**: Flick a paper ball into a bin with the fan on.
187. **Can Knock**: Three balls to clear a pyramid of cans.
188. **Slipper Throw**: Knock the can down and grab your slipper before you're tagged.
189. **Horseshoes**: Pitch for ringers, closer and closer.
190. **Egg Drop Defense**: Shoot the foxes, never the hens.
191. **Blowgun**: Blow into the microphone to fire. Harder goes farther.
192. **Ricochet Tank**: Bank shells off walls to hit what you can't see.
193. **Gravity Artillery**: Shells curve round planets on the way to the other base.
194. **Frisbee Golf**: Throw with a bend round trees into the chains.
195. **Marbles Ring**: Knock the marbles out of the ring and keep your shooter in.
196. **Ramp Roll**: Roll balls up the ramp into the high rings.
197. **Trick Shot**: Cup, wall, spoon, cup. Set the angles and drop the ball.
198. **Boomerang Range**: Hit three targets on one throw and catch it.
199. **Paintball Alley**: Pop out of cover, fire, duck. Watch for the reload.
200. **Star Gunner**: Aim by turning the phone, with enemies all around you.

## Logic puzzles

201. ★ **Jigsaw Sudoku** ✅: Nine crooked boxes instead of squares, with pencil marks and a saved game.
202. **Killer Cages**: Sudoku with sums: every cage must add up.
203. **Statue Park**: Place a set of shapes so none touch and the rest stays joined.
204. **Rail Loop**: Lay one track from A to B with the right count in each row.
205. **Dominosa**: Find where every domino lies in a grid of numbers.
206. **Heyawake Rooms**: Shade cells, room by room, and keep the white joined.
207. **Nurikabe Isles**: Raise islands of the right size in one sea.
208. **Ripple Rooms**: Fill rooms so equal numbers stay that far apart.
209. **Shikaku**: Cut the grid into rectangles of the right area.
210. **Fillomino**: Group cells into blocks as large as their number.
211. **Tapa Trail**: Clues tell you the runs around them. Join one wall.
212. **Galaxies**: Draw regions that look the same turned upside down.
213. **Aquarium**: Fill tanks to levels that match the edge counts.
214. **Thermometers**: Fill thermometers from the bulb to match the counts.
215. **Cave Walls**: Each number sees that many cells. Shade the rest.
216. **Kropki Dots**: Black dot doubles, white dot plus one.
217. **Norinori**: Shade dominoes, exactly two cells to a region.
218. **Yin Yang**: Two colors, both joined, no solid squares.
219. **Castle Wall**: Draw one loop. Arrows count the lines beyond them.
220. **Truth Tellers**: Knights never lie, knaves always do. Name them all.
221. ★ **Color Nonogram** ✅: Picture logic with three colors and bigger drawings.
222. **Hex Mines**: Minesweeping on hexagons, where no guess is ever needed.
223. **L Shapes**: Cut the whole grid into L shapes with their corners on the circles.
224. **Arrow Sums**: The arrow's digits add up to its circle.
225. **Snake Pit**: Hide a snake that never touches itself, from a few clues.

## Move and space puzzles

226. ★ **Crate Puller** ✅: Pull crates as well as push them, if you have room to back up.
227. ★ **Prism Lab** ✅: Slide mirrors, splitters and colored glass to light every target.
228. **Magnet Boots**: Walk on walls and ceilings, and switch off to fall.
229. ★ **Portal Rooms** ✅: Two portals, one box, and doors that need weight.
230. **Echo Self**: Record a run, then work with your past self to open doors.
231. **Rolling Block**: Tip a two-cube block over a floor with holes.
232. **Paint Cube**: Roll a cube and stamp each face where it belongs.
233. **Gravity Flip Box**: Turn the room so the key falls to the door.
234. **Laser Thief**: Reach the gem in as many moves as the beams allow.
235. **Traffic Knot**: Set every car's direction so none of them crash.
236. **Rope Untangle**: Drag the knots until no lines cross.
237. **Pipe Pressure**: Lay pipes ahead of water that is already flowing.
238. **Fold Maze**: Fold the paper so two parts of the path meet.
239. **Shrink Ray**: Grow or shrink blocks to climb out.
240. **Mirror Twins**: Two walkers, one mirrored. Bring both home together.
241. **Penguin Rescue**: Push ice floes so the chicks can cross.
242. **Sticky Blocks**: Everything you touch sticks to you. Fit through the exit.
243. **Shunting Yard**: Reorder wagons with one siding and a short engine.
244. **Mail Route**: Visit every house in the fewest steps.
245. **Domino Chain**: Place six dominoes so one push reaches the bell.
246. **Balance Scales**: Find the fake coin in three weighings.
247. **Turning Rings**: Turn overlapping rings to sort the beads.
248. **Stained Glass**: Slot shards into a window so every edge color meets its match.
249. **Moving Van**: Pack furniture into a van through one narrow door.
250. **Shadow Blocks**: Stack cubes so both shadows match the drawings.

## Word games

251. ★ **Word Hive** † ✅: Seven letters, one required. How many words can you find?
252. ★ **Letter Wheel** † ✅: Swipe letters in a wheel to fill a small crossword.
253. ★ **Mini Crossword** † ✅: A 5 by 5 crossword with new grids from a packed word list.
254. ★ **Word Groups** † ✅: Sixteen words, four hidden groups.
255. **Word Tower** †: Build words on top of words. Longer ones hold more weight.
256. **Anagram Sprint** †: Sixty seconds, six letters, every word counts.
257. **Letter Swap** †: Swap tiles until every row and column is a word.
258. **Word Chain Duel** †: Start with my last letter. No repeats.
259. **Two of Four**: Guess four words at once with shared guesses.
260. **Vowel Thief**: The vowels were stolen. Read the sayings anyway.
261. **Word Boxes** †: Spell round a square, never twice on the same side.
262. **Compound Bridge**: Find the word that joins both: fire ___ house.
263. **Crossword Duel** †: Place letter tiles for points against the phone.
264. **Typing Rain** †: Type falling words before they land.
265. **Spelling Boss** †: A monster you can only hurt with correct spelling.
266. **Hidden Words**: Find the animal hiding inside each sentence.
267. **Quote Drop**: Drop letters into columns to rebuild a saying.
268. **Silly Rhymes**: Find the rhyming pair behind each daft clue.
269. **Backwords**: Words that make other words in the mirror.
270. **Ghost Letters** †: Add a letter in turn, but don't be the one to finish a word.
271. **One Letter Off**: Change one letter in each word to mend the sentence.
272. **Word Snake**: A snake that must eat letters in spelling order.
273. **Bisaya Words**: Match Cebuano words to English, with streaks.
274. **Word Weight**: A is 1 and Z is 26. Make a word that weighs exactly this much.
275. **Morse Run**: Tap letters in dots and dashes to clear the hurdles.

## Cards, dice and casino-style

276. ★ **Klondike** ✅: The solitaire everyone knows, with undo.
277. ★ **FreeCell** † ✅: Every card face up. Nearly every deal can be won.
278. ★ **Spider** † ✅: One or two suits, eight runs to clear.
279. **Pyramid**: Pair cards that add to thirteen and clear the pyramid.
280. **Peak Run**: Clear three peaks, one up or one down, and build streaks.
281. **Golf Cards**: Seven columns, one waste pile, lowest score wins.
282. **Twenty-One**: Beat the dealer, with doubles, splits and pretend chips.
283. **Video Poker**: Keep the good ones, draw the rest. Pretend chips only.
284. **Poker Squares**: Place 25 cards to make ten poker hands.
285. **Gin Hand** †: Runs and sets against a rival who watches your discards.
286. **Crazy Suits**: Match the suit or number and get rid of your hand.
287. **Hearts** †: Dodge the hearts and the queen, or take them all.
288. **Old Maid**: Bluff the phone into taking the odd card.
289. **Power War**: War with three power cards you save for the right moment.
290. ★ **Five Dice** ✅: Three rolls, thirteen boxes, one bonus.
291. **Farkle Run**: Keep rolling for more, or bank before you lose it.
292. **Liar's Dice**: Bid on hidden dice and call the bluff.
293. **Dice Golf**: Nine holes played with dice. Stop when you like your lie.
294. **Craps Night**: The come-out roll with pretend chips and odds explained.
295. **Shut the Box**: Roll and flip the numbers down until none are left.
296. **Mahjong Pairs** †: Take free tiles in pairs from a layered pile.
297. **Domino Draw**: Draw dominoes against the phone, to a hundred points.
298. **Higher Lower**: Guess the next card. Bank the streak or push on.
299. **Shifting Pairs**: Find pairs while cards trade places, against a rival.
300. **Scoundrel's Deck**: A dungeon in a pack of cards: fight, heal, or run.

## Board games against the phone

301. ★ **Chess** † ✅: A full game with three levels, legal move hints and undo.
302. ★ **Checkers** ✅: Forced jumps, kings, and three levels of rival.
303. ★ **Backgammon** † ✅: The oldest race, with the doubling cube.
304. ★ **Sungka** ✅: The Filipino shell game: sow round the board and take big houses.
305. **Go Nine** †: Go on a small 9 by 9 board against a gentle rival.
306. **Gomoku**: Five in a row on a big board. The phone sees threats.
307. **Nine Men's Morris**: Make a mill, take a piece, then fly.
308. **Hex Bridge**: Join your two sides before the other player does.
309. **Dots and Boxes**: Close the box, take another turn. Mind the long chains.
310. **Ultimate Tic-Tac-Toe**: Nine boards in one. Your move picks their board.
311. **Chosen Piece**: Your rival chooses the piece you must place.
312. **Connect Drop 3D** †: Four in a row in a cube.
313. **Fox and Geese**: One fox, many geese, both sides playable.
314. **Nim Heaps**: Take from one heap. Can you beat a perfect player?
315. **Amazons**: Move a queen, burn a square, last to move wins.
316. **Lines of Action**: Bring your scattered pieces together first.
317. **Hare and Hounds**: Three hounds against one fast hare.
318. **Road Stones**: Stack flat stones into a road across the board.
319. **Royal Game of Ur**: A race from ancient Iraq, with four-sided dice.
320. **Senet**: The Egyptian race game, by the rules historians suggest.
321. **Snakes and Ladders Rush**: Choose which die to use, and set your own snakes.
322. **Ludo**: Four colors, three computer rivals, one six to get out.
323. **Tiny Shogi**: A 3 by 4 board where captured pieces change sides.
324. **Dama**: Filipino checkers, with kings that fly the long lines.
325. **Blob Split**: Split or jump, and turn every neighbor your color.

## Building and running things

326. ★ **Tiny Farm** ✅: Plant, water, sell. Crops keep growing while you're away.
327. ★ **Coffee Rush** ✅: Orders stack up. Pull, steam, pour and serve in order.
328. ★ **Idle Mine** ✅: Dig, hire, upgrade, and come back to a full cart.
329. ★ **Pocket City** † ✅: Place homes, shops and parks. Traffic is the boss.
330. **Lemonade Stand**: Set the price and the recipe by the weather.
331. **Burger Line**: Stack each burger to the ticket, faster every hour.
332. **Sari-Sari Store**: Stock the shelves, count change, decide who gets credit.
333. **Fish Tank Tycoon**: Feed, breed and sell fish without fouling the water.
334. **Zoo Keeper**: Who can live next to whom?
335. **Airport Tower**: Draw landing paths so no two planes meet.
336. **Train Timetable**: Draw lines between stations that keep appearing.
337. **Elevator Boss**: Run three lifts so nobody waits too long.
338. **Pizza Oven**: Top, bake and cut four pizzas at once.
339. **Bakery Clock**: Time doughs so everything comes out warm at seven.
340. **Hospital Queue**: Decide who is seen first as the ward fills up.
341. **Space Colony**: Air, water, food, power. Lose none of them.
342. **Theme Park** †: Place rides, set prices, keep the paths clean.
343. **Dragon Keeper**: Raise a dragon that remembers how you treated it.
344. **Garden Beds**: Good neighbors grow faster, bad ones wilt.
345. **Factory Belts** †: Turn belts and join machines to make the order.
346. **Stock Trader**: Pretend shares, real nerves. Buy low, sell in time.
347. **Barber Shop**: Copy the haircut in the photo with three tools.
348. **Street Food Cart**: Grill, dip and serve skewers without burning any.
349. **Night Market**: Choose the stalls, set the prices and beat the rain.
350. **Balloon Factory**: Fill each order's shape and don't pop it.

## Timing, rhythm and music

351. ★ **Four Lane Beat** ✅: Notes fall in four lanes to a tune made as you play.
352. ★ **Slide Piano** ✅: Hold, slide and flick notes along the strings as the tune builds.
353. **Drum Circle**: Copy the pattern, then add one hit of your own.
354. **Conductor**: Swipe the beat and bring each section in on time.
355. **One Beat Dungeon**: Everything moves on the beat, and so must you.
356. **Rhythm Jump**: The level is the drum part. Jump on the snare.
357. **Metronome Mind**: The click goes silent. Keep tapping in time.
358. **Bass Drop**: Hold through the build and let go on the drop.
359. **Marching Band**: Keep four rows in step as they turn.
360. **Loop Station**: Layer four loops until they match the song you heard.
361. **Clap Back** †: Clap into the microphone and it answers. Match it.
362. **Hum Flyer**: Sing or hum to steer a bird through the gates.
363. **Heartbeat**: Two rhythms, two thumbs. Keep both alive.
364. **Pin Drum**: Place pins on a turning drum so the tune comes out right.
365. **Skip Beat**: Tap every beat but the fourth, then the third.
366. **Call and Answer**: The band plays a line. Play one back that fits.
367. **Speed Chef**: Chop to the beat. Miss and lose a finger of carrot.
368. **Laser Harp**: Break the beams in order to play the melody.
369. **Break Dancer**: Hold poses on the beat and chain them into a routine.
370. **Echo Canyon**: Your notes come back late. Play a duet with yourself.
371. **Chord Catcher**: Catch the notes that belong to the chord.
372. **Tempo Train**: Shovel coal in time to keep the train at speed.
373. **Bell Tower**: Ring changes in the right order without a clash.
374. **Firework Show**: Launch so every burst lands on the beat.
375. **Hum Hunter**: Which way was the note, higher or lower? Smaller steps each time.

## Memory, speed and brain

376. ★ **Brain Decathlon** † ✅: Ten tiny brain games in a row for one score.
377. **Sum Swipe**: Swipe through neighbors that add up to the target.
378. **Card Flash**: See the tray for three seconds, then find what's gone.
379. **Waiter**: Remember who ordered what as people swap seats.
380. **Not That**: Do the opposite of what it says, unless it says please.
381. **Shade Hunter**: One tile is a shade off. It gets harder to see.
382. **Number Order Flash**: Numbers show for a blink. Tap them in order.
383. **Blind Walker**: Study the room. The lights go out. Walk to the door.
384. **Rule Finder**: Some shapes are let in and some aren't. Work out the secret rule.
385. **Count the Crowd**: How many sheep ran past?
386. **Stop the Twin**: Two pictures shift slowly. Tap when they match exactly.
387. **Mirror Draw**: Trace the shape with left and right swapped.
388. **Which Came First**: Was this picture before or after that one?
389. **Speed Sort**: Left pile or right pile, sixty cards.
390. **Reverse Echo**: Repeat the lights backwards.
391. **Math Dungeon**: Pick the doors whose sums leave you strongest for the boss.
392. **Zoom Out**: A close-up pulls back slowly. Name it early for more points.
393. **Two Tasks**: Balance a ball with one thumb and answer with the other.
394. **Pattern Break**: Spot the moment the pattern goes wrong.
395. **Clockwork Hands**: Three hands at three speeds. When will they line up?
396. **Left Right**: A shape for one thumb and a number for the other, at once.
397. **Peripheral**: Watch the center and catch what blinks at the edge.
398. **Story Check**: Read six lines, then spot the one that changed.
399. **Matrix Gap**: Which tile finishes the pattern? A new one each time.
400. **Fraction Pizza**: Cut pizzas into equal shares for odd-sized parties.

## Physics toys and skill

401. ★ **Rope Cutter** ✅: Cut ropes in the right order to feed the frog.
402. ★ **Ragdoll Fall** † ✅: Tumble down a hill and score every bump.
403. ★ **Sand Lab** ✅: Sand, water, fire, seeds. See what happens, then solve levels.
404. **Demolition Charge** †: Place three charges so the tower falls away from the house.
405. **Marble Machine**: Place ramps and funnels so the marble rings each bell.
406. **Trebuchet**: Set the weight, sling and release, and break your own record.
407. **Gear Climb**: Jump from turning gear to turning gear.
408. **Bridge Trucks** †: Build a truss on a budget, then send a truck over.
409. **Chain Flail**: Swing a ball on a chain round your finger to clear the blocks.
410. **Jelly Tower** †: Stack wobbling jellies as high as they'll go.
411. **Magnet Maze**: Pull a steel ball through a maze with two magnets.
412. **Water Slide**: Draw the slide that lands the swimmer in the pool.
413. **Tilt Table**: Tip a plate and roll five balls into five holes.
414. **Balancing Rock**: Set real-looking stones on top of each other.
415. **Bottle Flip Room**: Flip it onto shelves, stools and a moving fan.
416. **Paper Plane**: Fold, trim and throw for distance and loops.
417. **Cushion Cat**: Fling a cat from cushion to cushion round the house.
418. **Pendulum Painter**: Swing a dripping can to match the drawing.
419. **Orbit Builder**: Fling planets and keep the solar system from falling apart.
420. **Penny Pusher Duel**: Slide coins along the table and hang one off the edge.
421. **Soap Film**: Blow a bubble through a room full of pins.
422. **Kite Fight**: Loop your line round theirs and cut it.
423. **Chain Reaction Room**: One tap. Fans, springs and balls do the rest.
424. **Unicycle**: Lean the phone to stay up. Juggle for extra points.
425. **Ice Cream Stack**: Catch scoops on a cone that leans more with each one.

## Two players on one phone

426. ★ **Table Soccer** ✅: Flick discs from both ends of the phone, first to three.
427. **Tug of War**: Tap in rhythm, not fast. A mistimed pull slips.
428. **Snap Duel**: Two halves of the screen, one matching pair. Hit it first.
429. **Tank Duet**: Two tanks, two thumbs each, one small arena.
430. **Finger Sumo**: Push the other blob off the ring with your finger.
431. **Thumb Race**: Two runners, and power-ups you throw at each other.
432. **Light Trails**: Leave a wall behind you and box the other in.
433. **Split Snake**: Two snakes, one screen, shared apples.
434. **Blind Bid**: Pass the phone, bid in secret, win the best treasures.
435. **Spy Grid**: One gives a one-word clue, the other finds the agents.
436. **Copycat**: Make a move with four taps. They repeat it and add one.
437. **Paint Floor**: Two rollers, one floor. Most paint after a minute wins.
438. **Bomb Words**: Say a word with these letters, pass the phone before it blows.
439. **Reaction Duel**: Tap when it turns green. Fakes cost a point.
440. **Pirate Dig**: Hide your chest, then dig for theirs.
441. **Two-Player Dots**: Claim land by closing loops of dots.
442. **Math Showdown**: The same sum at both ends. Fastest right answer wins.
443. **Mirror Chess**: Turn a mirror or move a piece, then fire.
444. **Mini Volley**: Two blobs, one ball, one net.
445. **Trivia Tower** †: Right answers add to your tower, wrong ones shake it.
446. **Co-op Copter**: One steers, one lifts. Rescue ten people.
447. **Two Keys**: Each sees half the plan. Talk your way out.
448. **Spoons**: Quick grab when four match. Someone is always left out.
449. **Patintero**: Cross the lines past the guard, then swap sides.
450. **Quiz Buzzer Duel** †: Buzz in early for more points, and more risk.

## Uses the phone itself

451. ★ **Breath Balloon**: Blow into the microphone to fly a balloon over the hills.
452. ★ **Shake the Safe** ✅: Turn the phone and feel for the click that opens the lock.
453. ★ **Tilt Maze Deep** ✅: A rolling-ball maze with floors, holes, keys and doors.
454. **Compass Treasure**: Turn on the spot to find the bearing, then dig.
455. **Whisper Monster**: Stay quiet or it wakes. It hears you through the microphone.
456. **Shout Jump**: A runner that jumps as high as you are loud.
457. **Phone Fishing**: Cast with a flick of the wrist and feel the bite.
458. **Laser Sword Dojo**: Swing the phone to block. Buzzes tell you which side.
459. **Pocket Chef**: Flip the pan with the phone, and shake to season.
460. **Spirit Level Tower**: Keep the phone flat while the tower grows.
461. **Heartbeat Hunt**: Buzzes get faster as your finger nears the hidden spot.
462. **Morse Buzz**: Read letters by touch alone.
463. **Marble Labyrinth Race**: Tilt against ghosts of your last three runs.
464. **Dowsing Rod**: Walk and turn to find water with the compass.
465. **Flip Race**: Turn the phone face down on the beat to dodge the light.
466. **Candle Keeper**: Shield the flame from wind with your thumbs.
467. **Five Finger Twist**: Hold numbered dots with more and more fingers.
468. **Sound Memory** †: Which of the sounds is missing this time?
469. **Step Quest**: Real steps move your hero along the road.
470. **Bat Cave**: A black screen, stereo clicks and an exit to find.
471. **Drum Sticks**: Drum in the air with the phone, in time.
472. **Weather Room**: Blow for wind, tap for rain and tilt for sun to grow the plant.
473. **Egg Carry**: Walk across the room without cracking the egg.
474. **Stairs Challenge**: Climb real stairs to lift a rocket, using air pressure.
475. **Color Safari** †: Find something red, now teal, with the camera.

## Short stories, mystery and odd ones

476. ★ **Case Machine** ✅: A new crime every time: five suspects, three clues, one liar.
477. ★ **Fog Signals** ✅: Ships call in the fog. Guide them with a few words.
478. **You Are the Boss**: Play the final boss and lose convincingly.
479. **Reverse Invaders**: You are the invaders. Get past the cannon.
480. **Pet Rock Olympics**: Three events. Your rock is not good at any of them.
481. **Museum Night**: Exhibits move when you look away. Put them back by dawn.
482. **Time Loop Cafe**: The same five minutes. Learn enough to save the cake.
483. **Cat on a Keyboard**: You're the cat. Ruin the email before they return.
484. **Elevator Small Talk**: Pick the right thing to say before floor twenty.
485. **Ghost Roommate**: Scare the visitors, keep the nice one.
486. **Letter Censor**: Which lines do you let through?
487. **Border Stamp**: Check the papers, find the mismatch, stamp.
488. **Goose Trouble**: Steal the gardener's hat without being chased off.
489. **Tiny Heist**: Plan six moves, then watch the robbery play out.
490. **Moon Garden**: Slow puzzles with plants that only grow in the dark.
491. **Sleepwalker**: Move the furniture to keep them safe.
492. **Robot Therapist**: Work out which part is broken from what it says.
493. **Alien Menu**: Learn the language by ordering dinner.
494. **Lost Property**: Work out whose bag this is from what's inside.
495. **Fortune Fish**: Net wishes from a pond. Each one has a price.
496. **Duck Inspector**: Follow footprints and find the bread.
497. **Courtroom**: Object at the right moment. Too often and you're out.
498. **Message in a Bottle**: Work out the island from what washes up.
499. **Wrong Door**: Every room is ordinary but one. Notice what changed.
500. **The Button**: Don't press it. It has a hundred ways to persuade you.
