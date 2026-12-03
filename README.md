# OneSteinerTreeWeb

I built this interactive web page during my PhD as a research tool for the _1-Steiner tree_ problem (briefly
outlined below). With it, I computed exact solutions for point sets I chose and compared them with the order-*k*
Voronoi diagrams of the same points, looking for structure in optimal Steiner points that could lead to a faster
algorithm (the [Context](https://github.com/anthonydangelo/OneSteinerTreeProblem#context) section of
OneSteinerTreeProblem's README says where that led). In 2026 I brought the page back so that anyone can run it on
their own computer.

The page is a front end for two other projects of mine, each in its own repository:

- [OneSteinerTreeProblem](https://github.com/anthonydangelo/OneSteinerTreeProblem) computes a 1-Steiner tree
  with an implementation of the Georgakopoulos–Papadimitriou algorithm.
  Given an input point set ***P***, the program computes a single extra point ***s*** (a Steiner point)
  such that the minimum spanning tree (MST) of ***P*** ∪ {***s***} is as short as
  possible. The program can also output every candidate Steiner point,
  as well as the Overlaid Oriented Dirichlet Cell arrangement
  (OODC, also known as the Overlaid Oriented Voronoi Diagram) that produced these Steiner points.
- [OrderKVoronoiD](https://github.com/anthonydangelo/OrderKVoronoiD) computes order-*k* Voronoi diagrams.
  It is essentially a wrapper for a CGAL demo.

This web page uses a form and [GeoGebra](https://www.geogebra.org) (GGB) to get input for the programs
(the user draws points in the GGB drawing, or makes random ones with a button in the form),
and then uses GGB to draw the results.
The page also presents the results of the Steiner tree computation in tables.
A small Python server (`server.py`) runs the programs for the page.

**Reference:** Georgakopoulos & Papadimitriou (1987). The 1-Steiner
Tree Problem. *Journal of Algorithms*, 8(1), 122–130.

![The page after a computation with six input points, P1 to P6: the best Steiner point, P7, and its tree in yellow,
the MST of the input points in purple, and the OODC faces that produced P7 highlighted in red; the list of points on
the left, and the colour legend below the drawing](images/screenshot.png)

*Figure 1: the 1-Steiner tree of six points, computed by [OneSteinerTreeProblem](https://github.com/anthonydangelo/OneSteinerTreeProblem). The best
Steiner point P7 and its tree are in yellow, the input points' MST in purple, and the OODC faces that produced P7 in
red. Made with [GeoGebra®](https://www.geogebra.org) (© GeoGebra GmbH).*

## Contents

- [Requirements](#requirements)
- [Setup](#setup)
- [Quick start](#quick-start)
- [Help](#help)
- [The server](#the-server)
- [Troubleshooting](#troubleshooting)
- [Acknowledgements](#acknowledgements)
- [License](#license)

## Requirements

- Linux on x86-64 (the programs' release builds; they're statically linked, so nothing else needs installing
  for them).
- Python 3.5 or later (standard library only).
- A desktop browser. Tested in a Chromium-based browser; others should work but are untested. Phones and
  tablets aren't supported.
- An internet connection when the page loads: the embedded GeoGebra comes from GeoGebra's servers.

## Setup

1. Get `index.html` and `server.py` into one folder: the easiest way is the "Source code (zip)" of the
   [latest release](https://github.com/anthonydangelo/OneSteinerTreeWeb/releases/latest), which has every file
   in this repository; or download the two files from the repository itself.
2. Download the two programs from their v2.0 releases into the same folder:
   - `OneSteinerTreeProblem-v2.0-linux-x86_64` from
     [OneSteinerTreeProblem v2.0](https://github.com/anthonydangelo/OneSteinerTreeProblem/releases/tag/v2.0)
   - `OrderKVoronoiD-v2.0-linux-x86_64` from
     [OrderKVoronoiD v2.0](https://github.com/anthonydangelo/OrderKVoronoiD/releases/tag/v2.0)

   Use these plain builds, not the `-perf` ones. Each release also has a `.sha256` file to check the download
   with `sha256sum -c`.
3. Make the programs executable:

   ```bash
   chmod +x OneSteinerTreeProblem-v2.0-linux-x86_64 OrderKVoronoiD-v2.0-linux-x86_64
   ```

4. Start the server, then open <http://localhost:8000> in your browser:

   ```bash
   python3 server.py
   ```

   Press Ctrl+C in the terminal to stop it.

If you built the programs yourself, put them next to `server.py` under their plain names
(`OneSteinerTreeProblem`, `OrderKVoronoiD`), or give their paths with `--osp` and `--okvd`.

## Quick start

1. Open the page. The drawing has three points, X, Y and Z, and they're in the list (step 1 on the page).
2. Choose the _Point_ tool in GeoGebra's toolbar and click three empty spots in the drawing. Each new point joins
   the list (a note at the top of the list says so), and the number of points follows the list: 6.
3. In step 2 on the page, press **Compute 1 Steiner Tree**. The page is covered while the program runs, then:
   - the drawing is cleared and redrawn: the input points (now named P1 to P6), the best Steiner point (in
     yellow; the candidate Steiner points are named after the input points, so it's P7 or later) and its tree,
     and the MST of P1–P6 are shown in the drawing;
   - under the drawing, the first table lists every candidate Steiner point, ordered by increasing tree length,
     and the second table lists the OODC faces (the tables are described in more detail below).
4. **Show original MST** is ticked by default so you can compare the input points' own tree (i.e., the MST of *P*) with
   the best Steiner tree. The length of the MST of *P* is
   shown above the tables; each candidate's tree length is in the table's "MST Length" column.
   When we refer to the length of the MST in the context of a Steiner point *s*, we mean the length of
   the MST of the set *P* ∪ {*s*}. For a Steiner point *s*, we may also call this MST the Steiner tree.
5. In the Steiner point table, the first row is the best solution.
   Each candidate Steiner point is the geometric median of 3 or 4 of the input points that define a face of
   the OODC, though several faces may produce the same subset.
   Tick **Show Faces** in the first row: the OODC faces the best point was computed from
   are highlighted; i.e., the faces whose defining set contains the set from the "Geom Median for" column.
6. In step 3 on the page, enter order 2 in the "Order" box and press **Get Voronoi Diagram**: the order-2 Voronoi diagram
   of the six input points appears. Untick **Show diagram** to hide it.
7. Press GeoGebra's "Undo" button a few times: the drawing steps back, and the page's checkboxes follow it.
8. The "Clear All" button under the GGB drawing clears the drawing, any results, and the list of points.
   You can press "Undo" to restore the drawing and the list of points, but the results tables are gone.

## Help

### The three steps

1. **Points:** make the **list** of input points.
2. **Steiner tree:** "Compute 1 Steiner Tree" (or just "Compute") finds the best single point to add to the points
   (a Steiner point) to make their minimum spanning tree as short as possible.
3. **Voronoi diagram:** the order-*k* Voronoi diagram of the list points.

The non-graphical results appear under the drawing. The line under each button says what it will use.

### Points

- You can draw points in the GGB drawing. With "Add new points" ticked, every new point joins the _list_,
  including points GGB makes for other objects (a line's end points, for example). The box affects only points
  you draw: the points the page draws for its results (Voronoi and OODC vertices, candidate points) never join
  the list, and the page never ticks or unticks the box itself.
- You can also change the list by typing an existing point's name in "Add an existing point" or "Remove a point".
  Each such change is an undo step. Deleting a point in GGB removes it from the list.
  The list shows the newest point first.
  Notes at the top of the list say what was added or removed.
- The list is used for three things:
  - **Compute** (the Steiner tree): with "Start from the listed points" ticked, it uses the listed points,
    adding random ones if "Number of points" asks for more. Unticked, it ignores the list and uses only new
    random points; after the computation, the list holds the points used.
  - **The random-points button:** with "Start from the listed points" ticked, it keeps the listed points and
    fills the list up to the number in the "Number of points" box; unticked, it replaces the list.
    The button's label and the line under it say which it will do.
    The button always clears the drawing. Afterwards, "Start from the listed points" is ticked, so "Compute"
    uses the new points; pressing the button again keeps them (untick the box to replace them). With "Use this
    seed", the same seed gives the same points; "Use the time as the seed" gives new ones each time. (Drawing
    the same points again adds no undo step: GeoGebra saves a step only when the drawing changes.)
  - **The Voronoi diagram** always uses the whole list; the "Start from the listed points" box doesn't affect it.
- "Show label on input points" shows or hides the input points' names. (GeoGebra shows a point's name when you
  rename it, even with the box unticked; untick the box again to hide it.)
- "Number of points" is how many input points to use in the Steiner tree computation. It also sets how many
  points the random-points button produces.
  With "Follow list size" ticked, the number in the "Number of points" box matches the list; typing a number
  unticks "Follow list size".
  - With more points in the list than the number in the "Number of points" box,
    the bottom points in the list are used (the newest points, at the top of the list, are dropped), and
    "Compute" is greyed out until you change the number or the list, or tick "Override" (for one computation).
  - With fewer points in the list than the "Number of points" box asks for,
    random points are added (the same ones for the same seed), and the list then holds them all.
- Under "Advanced", you can change the seed for the programs' random number generator ("Use this seed", or
  "Use the time as the seed"), and the range of the random points.
  After each run, the seed field shows the seed used, so a time seed can be reused: knowing the seed lets you
  reproduce results.

### Computing

- "What "Compute" returns" chooses the output:
  - **Full result:** the information for every candidate Steiner point, and the whole OODC arrangement.
  - **Best tree only:** only the information for the best Steiner point.
  - **Best tree + its faces:** in addition to the information for the best Steiner point, the OODC faces whose
    defining set of input points contains the subset whose geometric median the best Steiner point is
    (in other words, the faces that might have produced the Steiner point).
  - **Best tree + all faces:** the information for the best Steiner point, and the whole OODC arrangement.

  The OODC arrangement is always clipped to the convex hull of the input points.
  Computing takes the same time in every mode; what differs is the size of the answer and what there is to
  draw. Each mode has its own point limit (see [Limits and speed](#limits-and-speed)).
- **Every computation clears the whole drawing first**, then draws the input points again (named P1, P2, ...,
  sorted by *x*, then *y*). Anything else you drew is gone, so draw extras afterwards.
- The page is covered while the program runs; "Cancel" (or Esc) stops it. When the result is drawn, the page
  sometimes scrolls by itself (to the top, or to where the tables start); we haven't found why.
- The status line shows the latest message. If the status line is scrolled out of view, the message also pops
  up at the top right.

### Reading the results

![The results under the drawing for the six points in Figure 1: the MST length and the show/hide boxes,
then the Steiner point table on the left (P7 first, with its Visible, Show Tree and Show Faces boxes ticked, and the
black row after P18) and the OODC table on the right, with the faces that produced P7 ticked under Face](images/tables.png)

*Figure 2: the results tables for the six points of Figure 1. With P7's "Show Faces" ticked, the faces whose input
points include its "Geom Median for" set (P1, P2, P3, P4) are highlighted, and ticked under "Face" in the OODC table.
The black row separates the candidates whose tree is shorter than the input points' MST (36.24648) from the rest.*

- **The Steiner point table** lists the candidate points, ordered by increasing Steiner tree length.
  The best Steiner point and its tree are shown after the computation.
  The black row in the table separates the candidates whose Steiner tree is shorter than the MST of the input
  points alone from those whose tree is at least as long.
  Each row starts with the candidate's name and coordinates.
  - "Visible" and "Show Tree": show the candidate and its tree.
  - "MST Length": the length of the candidate's Steiner tree.
  - "Coincides with:": the geometric median of a subset of input points can coincide with an input point.
    If it does for this candidate, that input point is listed here.
  - "Geom Median for:": the subset of input points whose geometric median this candidate is.
  - "Neighbours:": the input points next to the candidate in its Steiner tree.
  - "Show Faces": highlights the OODC faces the candidate was computed from (the point doesn't have to lie in
    them), that is, the OODC faces whose defining set contains the "Geom Median for" set as a subset.
- **The boxes above the tables** show or hide the input points' MST, the convex hull of the input points,
  the OODC's vertices, the OODC's faces, and the names of the OODC faces: "Show face labels" shows the names
  of every face of the OODC, highlighted or not, and "Show labels on highlighted faces" shows the names of the
  highlighted faces (it matters only while "Show face labels" is off).
- **The OODC table:**
  - "OODC Name": the OODC face's name.
  - "Associated Input Points": the input points that define this face of the OODC.
  - "Face" (under "Highlight"): highlights the OODC face (it shows even with "Show OODC Faces" off).
  - "Sites" (under "Highlight"): highlights the input points in the "Associated Input Points" column.
- A long or wide table scrolls inside its own box, at most 80% of the window's height; its headings stay at the
  top while its rows scroll. A table too wide for its box also has a sideways scroll bar just above it.
- OODC faces and vertices are created and drawn the first time they're shown.
  That takes longer as the result grows; while they're being created, the page is covered, with a progress
  notice.
- **Layers:** the page draws each kind of object in its own GeoGebra layer, so a redrawn object never covers a
  different kind. From the bottom: OODC faces, the convex hull, the input points' MST, the candidates' trees, the
  Voronoi diagram, your own drawings, the input and candidate points, and the OODC vertices. A point you draw
  that joins the list goes with the input points; a point taken off the list with "Remove a point" goes back to
  its own kind's layer (yours, for a point you drew).
- A tiny face may seem to show only its name: zoom in to see it (click the drawing, then use the scroll wheel).
- The page's own objects (OODC faces, vertices and edges, the convex hull, tree edges, Voronoi objects, and the
  page's hidden helpers) are auxiliary objects: GeoGebra's algebra view lists them only with "Auxiliary Objects"
  turned on.

### Voronoi diagrams

![The order-3 Voronoi diagram of the six input points of Figure 1, drawn in green with its vertices, and the input
points P1 to P6; the Steiner point and the trees are hidden](images/voronoi.png)

*Figure 3: the order-3 Voronoi diagram of the six points of Figure 1, computed by [OrderKVoronoiD](https://github.com/anthonydangelo/OrderKVoronoiD).
Within each region, the three nearest input points are the same. Made with [GeoGebra®](https://www.geogebra.org) (© GeoGebra GmbH).*

- Enter an order and press "Get Voronoi Diagram". It always uses the whole list. With *n* points, the order can
  be 1 to *n* - 1 (order *n* and up is the whole plane).
- "Show diagram" shows or hides the diagram for the order in the "Order" box, once it's been computed.
- Adding or removing a list point deletes the diagrams (they were for the old list); an "Undo" can bring them
  back. Putting the list back as it was (removing the points you just added, say) doesn't bring them back: use
  "Undo" (once per list change), or "Get Voronoi Diagram" again.
  A computation ("Compute", or the random-points button) also deletes them, even for the same points: get the
  diagram again afterwards. An "Undo" of the computation brings them back.
  Moving a list point hides the diagram; an "Undo" of the move brings it back. (Moving the point back by hand,
  or typing its old coordinates, doesn't: the point would have to be exactly where it was, and the coordinates
  shown are rounded.) "Get Voronoi Diagram" computes a new one.

### Changing the drawing

- **The results describe the computation.** Moving, deleting or adding points doesn't change the results in
  the tables. Moving a point stretches the tree edges attached to it, but the lengths in the tables stay as
  computed.
- **Deleted tree edges:** ticking a tree's box again ("Show original MST", or a candidate's "Show Tree") draws
  the tree's missing edges again, including any edges you deleted.
- **Deleted input points:** when you delete one of the computation's input points, a message says so, and its
  name is greyed out and struck through in the tables until an "Undo" brings it back. Deleting a point also
  deletes its tree edges; the rest of the tree stays, and so does its box's tick. Ticking a tree's box draws
  every edge whose input points still exist, and a message names the deleted points whose edges are left out;
  the box unticks only if none of the tree's edges can be drawn. Highlighting a face's sites says which of them
  are missing.

  **Careful:** GeoGebra can give a deleted point's name to a new point, and the tables can't tell the two apart.
- **Renames** are followed everywhere: in the list and in the tables. You can "Undo" and "Redo" a rename. The
  page's own names (for example, a candidate point not drawn yet) can't be taken; such a rename is undone
  with a message. So is a rename to a name already in use by a point the page keeps track of (GeoGebra would
  rename that point, P2 to P2_{1} for example). If a "Redo" brings back a rename the page took back, the page
  takes it back again, with a message.
  **Careful:** a rename of one of the page's own objects (a candidate Steiner point, for example) may not
  survive "Undo" and "Redo": in our tests, GeoGebra's undo step didn't always include it.
- **Undo and Redo** cover the web page's work too, not just GGB's: the list, the checkboxes, and the tables
  follow the drawing.
  - Computations and Voronoi diagrams can always be undone and redone.
  - The tables show only the latest computation: a new "Compute" replaces them. After an "Undo" past the
    computation that made them, the tables are greyed out and their checkboxes are switched off. A "Redo"
    that brings the computation back makes them usable again (a message says so); otherwise, compute again.
  - The page keeps the results of the latest computation only (in the page itself, not in the drawing). An
    "Undo" back to an earlier computation brings back that computation's drawing, but not its tables.
    Reloading the page clears everything, the drawing included.
  - With "Make page actions undoable" ticked (beside the "Clear All" button), each thing the page does to the
    drawing (showing, hiding, highlighting) is its own undo step, so "Undo" and "Redo" step through them one
    at a time.
  - Unticked, the page's actions get no undo steps of their own: "Undo" goes back to the step before your
    last GGB action, computation, or list change ("Add an existing point" or "Remove a point"), taking back
    any page actions done since then. For example: Compute,
    tick "Show OODC Faces", then "Undo": the faces and the computation are both undone.
  - Each undo step keeps a copy of the whole drawing, so the more you do, the more memory the browser uses.
    GeoGebra's "Undo" and "Redo" get slower the more objects there are in the drawing.
  - **Tip:** to get a large drawing back, "Redo" is much faster than ticking a box again (for example, the first
    "Show OODC Faces").
- **"Clear All"** clears the drawing, the list, and the results.

### Limits and speed

- The **limits** line at the top right of the page shows how many points each computation accepts. By default:
  20 for the full result (its answer grows fast: about 380 MB at 96 points), 50 for the best-tree modes, and 20
  for the Voronoi diagram.
- "Edit limits" lets you change the limits until you reload the page. When you tick the box,
  it shows estimates of the time and memory needed for the number of points you enter. The estimates are based
  on measurements made on the developer's computer (a 4-CPU Ubuntu virtual machine) for random points. Unusual
  inputs can take longer and use more memory, and past the starting limits you're on your own.
- The server also stops any run after 10 minutes or past 2 GB (see [The server](#the-server)); the "Edit limits"
  panel warns when an estimate goes past those.
- For a large result, showing all the OODC faces or vertices, and working with the drawing, costs the browser
  time and memory. Browser memory readings vary: the browser frees memory when it chooses.

### Known GeoGebra quirks

- The page assumes GeoGebra's default settings; others may not work with it. For example, with "Navigation bar
  for construction steps" turned on (Settings → Graphics → Advanced), pressing the bar's play button clears the
  list.
- GeoGebra's right-click menu can stay open (several copies, if you right-click again). Click outside the drawing
  (the algebra list, the input bar, the toolbar, or the page outside the drawing) to close them; Esc closes only
  the last one opened.
- GeoGebra sometimes treats zooming as an undo step and sometimes not. After zooming, Ctrl+Z may undo the step
  before (for example, a computation) without offering a "Redo", so it can't be brought back. Use GeoGebra's
  "Undo" button instead, which kept the "Redo" in our tests (or compute the result again).
- The drawing's starting size fits the window when the page loads. Drag the yellow grip at its bottom-right
  corner to resize it (at least 300 × 300 pixels).

### Known general quirks

- In our tests, a number box sometimes kept counting on its own, all the way to its smallest or largest
  value, after we clicked in it with a touchpad, even while we used the arrow keys or typed. It didn't happen
  every time and we couldn't make it happen on purpose, so we don't know the cause. If it happens, click
  outside the box, click back in, and set the number again.

## The server

```bash
python3 server.py [--port 8000] [--osp PATH] [--okvd PATH] [--time-limit SECONDS] [--memory-limit MB]
```

- `--port`: the port to serve on (default 8000; from 1024 to 65535).
- `--osp`, `--okvd`: the programs' paths (default: next to `server.py`, under their release or plain names).
- `--time-limit`, `--memory-limit`: the hard stops for each run (default 600 seconds and 2048 MB; at least 1
  second and 64 MB).

The numbers are whole numbers, without units. For example:

```bash
python3 server.py --port 8001 --time-limit 300 --memory-limit 1024
```

serves the page at <http://localhost:8001> and stops each run after 300 seconds or past 1024 MB.

**Safety:** the server listens only on 127.0.0.1, so only this computer can reach it. It serves only the page,
checks every value the page sends, runs the programs directly (never through a shell), runs one computation at
a time, and accepts requests only from its own page (so other web sites open in the browser can't use it).

**Tests:** `python3 test-server.py` starts the server with short limits, runs its checks (about 15 seconds),
and stops it. It needs the two programs (under their release or plain names) and `index.html` next to
`server.py`.

## Troubleshooting

- **"GeoGebra could not be loaded" or "has not finished loading":** check the internet connection, then reload.
- **"Error: no answer from the server":** `server.py` has stopped; start it again.
- **The server says it can't find a program:** put it next to `server.py` (under its release name or its plain
  name), or use `--osp` / `--okvd`. If it says the program isn't executable, run the `chmod +x` command it shows.
- **"Address already in use":** another program uses port 8000; start the server with `--port 8001` and open
  <http://localhost:8001>.
- **The page says it and `server.py` don't agree:** use `index.html` and `server.py` from the same version.

## Acknowledgements

The page uses [GeoGebra](https://www.geogebra.org), loaded from GeoGebra's servers. GeoGebra is free for
non-commercial use under its own [license](https://www.geogebra.org/license); this repository doesn't include
it.

The first version of the page (2018) is my own. The 2026 work was done with help from Claude (Anthropic).
Claude wrote `server.py` and `test-server.py`, wrote most of the 2026 changes to the page, and drafted this
README; it also tested its changes with scripts of its own, which aren't included here. I directed the work,
made the design decisions, and tested the page in the browser. I reviewed the early changes closely, but not
all of the later ones.

## License

This project is licensed under the **GNU General Public License v3.0 or later** (see [LICENSE](LICENSE)). This
software is provided "as is", without warranty of any kind; see the LICENSE file for details.

The two programs it runs are separate projects, also licensed under the GPL v3 or later. GeoGebra isn't covered
by this license: the page loads it from GeoGebra's servers, under GeoGebra's own license (see
[Acknowledgements](#acknowledgements)).
