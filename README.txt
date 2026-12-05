Maze Search 3D (Panda3D)
Run:  pip install panda3d
      python maze_search_panda3d.py
Keep the folders fire2/ and compare/ next to maze_search_panda3d.py
(fire2 = levels, terrain, look, path effect and the fire;
 compare = comparison dashboard and race mode, member 3's feature I).

  maze_search_panda3d.py   Amira's game (her algorithms are untouched), importing fire2/ and compare/
  fire2/                   levels 2 and 3, terrain, look, path effect, fire
  compare/                 feature I: comparison dashboard (charts) + race mode (all five at once)
  CHANGES.txt              list of the changes

Controls: Space run/pause/resume, S step, X reset (or the buttons in the bottom bar; the View button there switches the camera), 1-5 algorithms, A race all (the same maze 5 times side by side, one per algorithm), D dashboard (charts), O show/hide results,
          W winner banner, R replay, N new maze, L level menu, H/T/F camera, M sound, ESC quit.

Race mode (A): all five algorithms run at the same time, each on its own copy of the SAME maze
(identical walls, terrain and, on level 3, fire), with its own character and its path in its own color (BFS sky blue, DFS pink,
UCS orange, Greedy green, A* violet). On level 3 the same hidden fire places wait for
every racer: the same fires light at the same moments on all five boards and block their tiles. A racer keeps walking
and only when the NEXT cell of its path is burning it stops and plans a new path from the cell it stands on.
When all five reach the goal, the results table and the comparison dashboard open.

Dashboard (D): the comparison panel. A table (path cost, path steps, explored nodes,
execution time, optimality, the data structure each algorithm uses) and four bar charts
(execution time, explored nodes, path length, path cost). The best value of every column
and every chart is lime, and the winner is the top row with its own line at the bottom.
Every number comes from the real runs in this session - nothing is made up. D works any
time there is at least one result; after a race it opens by itself. A race
uses the same maze for all five, so the numbers are directly comparable.

How to Play (top menu): four tabs - Search Algorithms, Data Structures, Maze Elements,
Controls - written from the real code (same costs, same keys, same behaviour).

Level 3 (Hard) - fire that appears DURING the run
  1. The run starts with NO fire anywhere.
  2. The agent walks its planned path. When it gets close to a fire place (2 cells), fire lights
     up there: a ball of fire with flames rising and flickering. The burnt tile does not move,
     only the flames do. Fire is a blocked tile.
  3. The agent keeps walking; only when the NEXT cell of its path is burning, it STOPS and plans a new path from the cell it is
     standing on (not from the start) to the goal, using the same algorithm.
  4. A short while later (8 steps of the agent) the fire goes out: flames gone, the tile is normal
     and walkable again.
Fairness: the fire places are chosen ONCE when the maze is made and are the same for all five
algorithms. The same maze lights the same fire places and puts them out in the same places for
every algorithm (the fire is reset before each run, and in the race every racer gets its own
fresh copy of the same fire places). Only a new maze (N) changes the fire places.
Switching algorithm, R or A never changes them. Which fires an algorithm actually meets depends
on whether its route passes there; the fire places themselves are chosen to sit on the routes of
all five algorithms (when the maze allows it).
Rules: fire only on level 3, the goal can always be reached, A (race all) runs the whole race
including the fire and the replanning, so its table and charts (cost / steps / nodes / ms) count
everything.

extras/ = 3D girl, victory effect (confetti, sound, banner, zoom), winner banner + optimality column.

Main menu (feature F, ui/main_menu.py since Part 4): the game opens on Play / Custom Maze / How to Play / Settings / Exit.
Esc = back one screen (game -> main menu). Keep the folders fire2/, compare/, extras/ and ui/ next to
maze_search_panda3d.py.

Part 5 - Main visualization screen layout (ui/layout.py)
  The game screen is now a full frame around the 3D maze (the maze itself is untouched):
    Header (top):      title, navigation buttons (Menu | Levels | How to Play | Settings), tagline.
    Left panel:        algorithm list (the selected one highlighted) + its data structure,
                       difficulty list (current level highlighted), search legend.
    Middle:            the 3D maze, only thin border lines and a "3D MAZE VIEW" caption.
    Right panel:       search status - algorithm, difficulty, start cell, goal cell, status,
                       explored nodes, path cost, path steps, camera.
    Mini map:          under the status values, in the right panel (I still hides it).
    Legend:            inside the left panel, one short line per entry (level 2/3 add terrain, level 3 fire).
    Bottom bar:        the status message (left) and the key hints (right).
    Search speed:      the slider sits under the mini map in the right panel (same value as Settings).
  The results table opens inside the maze area (top-left); the comparison dashboard opens centred.
  During a race (A) the two side panels step aside, so all five mazes stay visible, and a small
  race legend (one colour per algorithm) sits at the top.
  Part 5 is layout only: nothing on the panels runs an algorithm yet, the keys still do (1-5, A).
  Panels keep their height when the window is resized and stay anchored to the window edges.

Settings (top menu or the Settings button): sound effects, mini map, key hints, start camera and
search speed. All five are saved in settings.json (next to the game) and loaded on the next start.
Delete settings.json to go back to the defaults (sound on, speed 70, helicopter, mini map on, hints on).

