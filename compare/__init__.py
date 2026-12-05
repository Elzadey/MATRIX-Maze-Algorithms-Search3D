"""
Feature I (member 3): everything added on top of Amany's fire2 version.

  colors.py     - one color per algorithm, shared by the race and the dashboard
  dashboard.py  - comparison dashboard: bar charts of time / nodes / path length / cost
  race.py       - race mode: all five algorithms at once, five mazes side by side,
                  each racer and its path in the algorithm's color (level-3 fire included)

The game file (maze_search_panda3d.py) imports these as mixins; the hooks there are
marked with "compare/". Amira's search algorithms and the fire2 folder are untouched.
"""
