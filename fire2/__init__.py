"""
Everything that was added on top of the original maze game:

  settings.py  - sizes, LEVELS, THEME, all colors (edit here to change the look)
  state.py     - maze data shared with the game (grid / cost / terrain / level)
  terrain.py   - terrain types: road 1, grass 2, mud 5, water blocked
  levels.py    - level menu + legend
  scenery.py   - environment look: thin walls, tiled floor, decorations, labels
  path_fx.py   - glowing final path + pulsing lights

The game file (maze_search_panda3d.py) imports these and uses them as "mixins".
"""
