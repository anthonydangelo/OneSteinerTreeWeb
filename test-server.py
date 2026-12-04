#!/usr/bin/env python3
# Copyright (c) 2026 Anthony D'Angelo
# SPDX-License-Identifier: GPL-3.0-or-later (see LICENSE)
# Written with Claude (Anthropic); see the README's Acknowledgements.
"""Tests for server.py. Usage: python3 test-server.py [PORT]
Starts server.py (with short limits), runs the checks, stops it.
Needs the v2.0 programs (release names or plain names) and an index.html,
next to server.py. Takes about 15 seconds."""

import http.client
import json
import os
import subprocess
import sys
import tempfile
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
failures = 0


def request(method, path, body=None, headers=None, raw=None):
    h = {"Host": "localhost:{}".format(PORT)}
    if body is not None:
        h["Content-Type"] = "application/json"
    if headers:
        h.update(headers)
    conn = http.client.HTTPConnection("127.0.0.1", PORT, timeout=60)
    data = raw if raw is not None else (
        json.dumps(body).encode() if body is not None else None)
    conn.request(method, path, body=data, headers=h)
    r = conn.getresponse()
    out = r.read()
    conn.close()
    try:
        return r.status, json.loads(out.decode())
    except ValueError:
        return r.status, out


def check(name, cond, detail=""):
    global failures
    if cond:
        print("PASS  " + name)
    else:
        failures += 1
        print("FAIL  {}  {}".format(name, detail))


def with_server(time_limit, memory_limit, checks):
    # The server's log goes to a temporary file (a pipe could fill up and
    # block it); shown if the server fails to start.
    log = tempfile.TemporaryFile()
    server = subprocess.Popen(
        [sys.executable, os.path.join(HERE, "server.py"), "--port", str(PORT),
         "--time-limit", str(time_limit), "--memory-limit", str(memory_limit)],
        stdout=subprocess.PIPE, stderr=log)
    line = server.stdout.readline()  # wait for "Serving on ..."
    if not line.startswith(b"Serving on"):
        # server.py stopped at startup; show why.
        server.wait()
        log.seek(0)
        sys.exit("server.py did not start:\n" +
                 log.read().decode("utf-8", "replace"))
    try:
        checks()
    finally:
        server.terminate()
        server.wait()


def main():
    with_server(3, 200, run_checks)
    with_server(120, 64, memory_check)
    print("\n{} failure(s)".format(failures))
    sys.exit(1 if failures else 0)


def run_checks():
    s, d = request("GET", "/")
    check("GET / serves the page", s == 200 and isinstance(d, bytes))
    s, d = request("GET", "/limits")
    check("GET /limits", s == 200 and d.get("maxPoints") == 100 and
          d.get("outputModes") == ["best", "bestWithFaces", "bestWithOODC", "full"], d)
    s, d = request("GET", "/../server.py")
    check("no other files served", s == 404, s)

    s, d = request("POST", "/compute", {"command": "randomPoints",
                                        "numPoints": 5, "seed": 7})
    pts = d.get("result", {}).get("compResult", {}).get("inputPoints", []) \
        if s == 200 else []
    check("randomPoints", s == 200 and len(pts) == 5, (s, d))
    check("running time passed back", s == 200 and
          isinstance(d.get("seconds"), (int, float)) and d["seconds"] >= 0, d)

    s, d = request("POST", "/compute", {"command": "steinerTree",
                                        "points": [[0, 0], [4, 0], [0, 3]]})
    check("steinerTree", s == 200 and "candidateStPtDataList"
          in d.get("result", {}).get("compResult", {}), (s, str(d)[:200]))

    # Output modes: what each returns (candidates, arrangement faces).
    # (5 random points, seed 1: 15 candidates, 27 faces; 13 of them produce the best)
    shapes = {}
    for mode in ("full", "best", "bestWithFaces", "bestWithOODC"):
        s, d = request("POST", "/compute", {"command": "steinerTree",
                                            "mode": mode, "numPoints": 5,
                                            "seed": 1})
        r = d.get("result", {}).get("compResult", {}) if s == 200 else {}
        arr = r.get("odcArrangement")
        shapes[mode] = (s, len(r.get("candidateStPtDataList", [])),
                        None if arr is None else len(arr["arrangementFaces"]))
    full, best, faces, oodc = (shapes[m] for m in
                               ("full", "best", "bestWithFaces", "bestWithOODC"))
    check("mode full: all candidates, all faces",
          full[0] == 200 and full[1] > 1 and full[2], shapes)
    check("mode best: one candidate, no arrangement",
          best[0] == 200 and best[1] == 1 and best[2] is None, shapes)
    check("mode bestWithFaces: one candidate, some faces",
          faces[0] == 200 and faces[1] == 1 and 0 < faces[2] < full[2], shapes)
    check("mode bestWithOODC: one candidate, all faces",
          oodc[0] == 200 and oodc[1] == 1 and oodc[2] == full[2], shapes)

    s, d = request("POST", "/compute", {"command": "voronoiDiagram", "order": 2,
                                        "points": [[0, 0], [4, 0], [0, 3],
                                                   [5, 5]]})
    check("voronoiDiagram", s == 200 and
          d.get("result", {}).get("order") == "2", (s, str(d)[:200]))

    s, d = request("POST", "/compute", {"command": "voronoiDiagram", "order": 1,
                                        "points": [[0, 0], [0, 0], [1, 1]]})
    # Warnings on stderr (the program still succeeds) come back in "warnings".
    check("warning passed back: repeated point (OrderKVoronoiD)", s == 200 and
          "more than once" in d.get("warnings", ""), (s, d))
    s, d = request("POST", "/compute", {"command": "steinerTree", "numPoints": 3,
                                        "points": [[0, 0], [1, 1], [2, 0],
                                                   [5, 5]]})
    check("warning passed back: extra points (OneSteinerTreeProblem)",
          s == 200 and "first 3 of the 4" in d.get("warnings", ""),
          (s, str(d)[:200]))

    bad = [
        ("unknown command", {"command": "rm -rf"}),
        ("injection in numPoints", {"command": "randomPoints",
                                    "numPoints": "3; touch /tmp/PWNED"}),
        ("injection in a coordinate", {"command": "voronoiDiagram",
                                       "points": [[0, 0], [1, "1;id"]]}),
        ("bool as number", {"command": "randomPoints", "numPoints": True}),
        ("too many points", {"command": "steinerTree",
                             "points": [[i, i * i] for i in range(101)]}),
        ("order >= n", {"command": "voronoiDiagram", "order": 3,
                        "points": [[0, 0], [1, 0], [0, 1]]}),
        ("seed out of range", {"command": "randomPoints", "seed": 2 ** 31}),
        ("point not a pair", {"command": "voronoiDiagram",
                              "points": [[0, 0, 0], [1, 1]]}),
        ("unknown mode", {"command": "steinerTree", "mode": "-rf",
                          "points": [[0, 0], [1, 0], [0, 1]]}),
        ("mode not a string", {"command": "steinerTree", "mode": ["-b"],
                               "points": [[0, 0], [1, 0], [0, 1]]}),
        ("mode with randomPoints", {"command": "randomPoints", "mode": "best"}),
    ]
    for name, body in bad:
        s, d = request("POST", "/compute", body)
        check("refused: " + name, s == 400 and "error" in d, (s, d))
    check("no injected file", not os.path.exists("/tmp/PWNED"))

    s, d = request("POST", "/compute", raw=b"NaN", headers={
        "Content-Type": "application/json"})
    check("refused: non-object JSON", s == 400, (s, d))
    s, d = request("POST", "/compute", {"command": "voronoiDiagram",
                                        "points": [[0, 0], [1, 1e400]]})
    check("refused: infinite coordinate", s == 400, (s, d))
    s, d = request("POST", "/compute", raw=b'{"command":"randomPoints"}',
                   headers={"Content-Type": "text/plain"})
    check("refused: not JSON content type", s == 415, (s, d))
    s, d = request("POST", "/compute", {"command": "randomPoints"},
                   headers={"Host": "evil.example:{}".format(PORT)})
    check("refused: other Host (DNS rebinding)", s == 403, (s, d))
    s, d = request("POST", "/compute", {"command": "randomPoints"},
                   headers={"Origin": "http://evil.example"})
    check("refused: other Origin", s == 403, (s, d))

    # Big order-k run (20 sites, k = 10: ~2 minutes, ~150 MB on the VM)
    big = {"command": "voronoiDiagram", "order": 10,
           "points": [[(i * 37) % 101, (i * 59) % 103] for i in range(20)]}

    s, d = request("POST", "/compute", big)
    check("time limit stops a run", s == 504, (s, d))

    # Busy and cancel: start a big run in a thread, then a second request,
    # then cancel.
    result = {}
    t = threading.Thread(target=lambda: result.update(
        r=request("POST", "/compute", big)))
    t.start()
    time.sleep(1)
    s, d = request("POST", "/compute", {"command": "randomPoints"})
    check("second run turned away while busy", s == 503, (s, d))
    s, d = request("POST", "/cancel", {})
    check("cancel reports a run", s == 200 and d.get("cancelled") is True,
          (s, d))
    t.join()
    check("cancelled run reports it", result["r"][0] == 409, result["r"])
    s, d = request("POST", "/compute", {"command": "randomPoints"})
    check("server free again after cancel", s == 200, (s, d))



def memory_check():
    # 24 sites, k = 12 needs ~2 GB; the 64 MB cap stops it within seconds.
    mem = {"command": "voronoiDiagram", "order": 12,
           "points": [[(i * 37) % 101, (i * 59) % 103] for i in range(24)]}
    s, d = request("POST", "/compute", mem)
    check("memory limit stops a run", s == 507, (s, d))


if __name__ == "__main__":
    main()
