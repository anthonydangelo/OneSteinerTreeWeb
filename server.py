#!/usr/bin/env python3
# Copyright (c) 2026 Anthony D'Angelo
# SPDX-License-Identifier: GPL-3.0-or-later (see LICENSE)
# Written with Claude (Anthropic); see the README's Acknowledgements.
"""
server.py: a small local web server for the One Steiner Tree / order-k Voronoi
diagram web page.

It serves index.html and runs OneSteinerTreeProblem and OrderKVoronoiD for the
page. It listens only on 127.0.0.1, so it can be reached only from this
computer.

The two programs are looked for next to server.py, under their release
download names (OneSteinerTreeProblem-v2.0-linux-x86_64, ...) or their plain
names (your own build); --osp and --okvd give other paths.

Usage:
    python3 server.py [--port 8000] [--osp PATH] [--okvd PATH]
                      [--time-limit SECONDS] [--memory-limit MB]
then open http://localhost:8000 in a browser.

A Steiner tree request can ask for one of the program's output modes
(OUTPUT_MODES): the full result (the default), or only the best tree, with or
without OODC faces. GET /limits tells the page the point limits, the run limits
and the modes.

Safety:
  - Every value from the page is checked (type and range) before use, and the
    point list is re-encoded, so only clean values reach the programs.
  - The programs are started directly, never through a shell, so no input can
    become a command.
  - One run at a time; a second request while one runs is turned away. Each run
    has a time limit and a memory limit, and the page can cancel it.
  - Requests are accepted only from this server's own page (Host, Origin and
    Content-Type checks), so other web sites open in the browser can't use it.

Standard library only; works on Python 3.5 and later.
"""

import argparse
import glob
import json
import math
import os
import re
import resource
import signal
import socketserver
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE_FILE = os.path.join(HERE, "index.html")

# Limits of the programs themselves (see their --help).
MIN_POINTS = 3                 # OneSteinerTreeProblem: 3 <= n
MAX_POINTS = 100               # OneSteinerTreeProblem: n <= 100
MIN_GRID_LENGTH = 1
MAX_GRID_LENGTH = 1000000
MAX_SEED = 2147483647          # largest int the programs accept
MAX_BODY_BYTES = 1000000       # a request larger than this is refused
MAX_STDERR_CHARS = 2000        # how much of a program's stderr is passed back

COMMANDS = ("randomPoints", "steinerTree", "voronoiDiagram")

# What a steinerTree run returns (the page's "What Compute returns"): the
# program's output mode flag for each. "full" (the default) is everything.
OUTPUT_MODES = {
    "full": [],                  # every candidate and the whole OODC arrangement
    "best": ["-b"],              # --bestOnly: the best candidate's tree only
    "bestWithFaces": ["-f"],     # --bestWithFaces: + the faces that could produce it
    "bestWithOODC": ["-o"],      # --bestWithOODC: + the whole OODC arrangement
}


class BadRequest(Exception):
    """A request the server refuses, with a message for the page."""
    def __init__(self, message, status=400):
        Exception.__init__(self, message)
        self.status = status


# ---------------------------------------------------------------------------
# Checking the request
# ---------------------------------------------------------------------------

def get_int(body, name, low, high, default=None):
    """An integer field in [low, high]; missing -> default (or an error)."""
    value = body.get(name, None)
    if value is None:
        if default is None:
            raise BadRequest("missing " + name)
        return default
    # bool is a subclass of int in Python; don't accept true/false as numbers.
    if isinstance(value, bool) or not isinstance(value, int):
        raise BadRequest(name + " must be a whole number")
    if value < low or value > high:
        raise BadRequest("{} must be between {} and {}".format(name, low, high))
    return value


def get_bool(body, name):
    value = body.get(name, False)
    if not isinstance(value, bool):
        raise BadRequest(name + " must be true or false")
    return value


def get_points(body, min_count):
    """The point list: [[x, y], ...] of finite numbers, re-encoded as JSON."""
    points = body.get("points", None)
    if not isinstance(points, list):
        raise BadRequest("points must be a list of [x, y] pairs")
    if len(points) < min_count:
        raise BadRequest("at least {} points are needed".format(min_count))
    if len(points) > MAX_POINTS:
        raise BadRequest("at most {} points are allowed".format(MAX_POINTS))
    clean = []
    for p in points:
        if not isinstance(p, list) or len(p) != 2:
            raise BadRequest("each point must be an [x, y] pair")
        pair = []
        for c in p:
            if isinstance(c, bool) or not isinstance(c, (int, float)):
                raise BadRequest("point coordinates must be numbers")
            # (float() of a huge whole number overflows: too large as well)
            try:
                finite = math.isfinite(float(c))
            except OverflowError:
                finite = False
            if not finite:
                raise BadRequest("point coordinates must be finite numbers "
                                 "of a usable size")
            pair.append(c)
        clean.append(pair)
    # json.dumps writes floats with repr, which round-trips exactly.
    return json.dumps(clean, separators=(",", ":"))


def build_command(body, osp_path, okvd_path):
    """Check the request and return the program's argument list."""
    command = body.get("command", None)
    if command not in COMMANDS:
        raise BadRequest("unknown command")

    if command == "voronoiDiagram":
        points_json = get_points(body, 2)
        n = len(json.loads(points_json))
        order = get_int(body, "order", 1, n - 1, default=1)
        return [okvd_path, "--no-mutex", "-o", str(order), "-i", points_json]

    # randomPoints and steinerTree: OneSteinerTreeProblem
    args = [osp_path, "--no-mutex"]
    if command == "randomPoints":
        args.append("-p")
        if body.get("mode", None) is not None:
            raise BadRequest("mode is only for steinerTree")
    else:
        mode = body.get("mode", "full")
        if not isinstance(mode, str) or mode not in OUTPUT_MODES:
            raise BadRequest("mode must be one of: " +
                             ", ".join(sorted(OUTPUT_MODES)))
        args += OUTPUT_MODES[mode]
    args += ["-n", str(get_int(body, "numPoints", MIN_POINTS, MAX_POINTS,
                               default=MIN_POINTS))]
    if body.get("gridLength", None) is not None:
        args += ["-g", str(get_int(body, "gridLength",
                                   MIN_GRID_LENGTH, MAX_GRID_LENGTH))]
    if get_bool(body, "trueRandom"):
        args.append("-r")
    elif body.get("seed", None) is not None:
        args += ["-s", str(get_int(body, "seed", 0, MAX_SEED))]
    if body.get("points", None) is not None:
        # With -i, the program uses (up to -n of) these points.
        args += ["-i", get_points(body, 1)]
    return args


# ---------------------------------------------------------------------------
# Running a program: one at a time, with limits, cancellable
# ---------------------------------------------------------------------------

class Runner(object):
    def __init__(self, time_limit, memory_limit_mb):
        self.time_limit = time_limit
        self.memory_bytes = memory_limit_mb * 1024 * 1024
        self.busy = threading.Lock()      # held for the whole run
        self.guard = threading.Lock()     # protects the fields below
        self.process = None
        self.cancelled = False

    def _child_setup(self):
        # Runs in the child just before the program starts: the memory cap.
        # (Python warns that this hook isn't safe in a program with threads,
        # as this server is; a single setrlimit call is the least it can do,
        # and there's no other way to cap the child's memory before it starts.
        # Its own process group comes from start_new_session, which is safe.)
        resource.setrlimit(resource.RLIMIT_AS,
                           (self.memory_bytes, self.memory_bytes))
        return

    def cancel(self):
        """Stop the current run, if any. Returns True if one was running."""
        with self.guard:
            if self.process is None:
                return False
            self.cancelled = True
            self._kill(self.process)
            return True

    @staticmethod
    def _kill(process):
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except OSError:
            pass  # already finished

    def run(self, args):
        """Run args; return the program's stdout (bytes), stderr (str) and
        running time in seconds (wall clock, from start to exit)."""
        if not self.busy.acquire(False):
            raise BadRequest("another computation is running; wait for it "
                             "to finish or cancel it", status=503)
        try:
            with self.guard:
                self.cancelled = False
                try:
                    # start_new_session: its own process group, so cancel and
                    # the time limit kill it and nothing else.
                    self.process = subprocess.Popen(
                        args, stdin=subprocess.DEVNULL,
                        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                        cwd=HERE, start_new_session=True,
                        preexec_fn=self._child_setup)
                except OSError as e:
                    raise BadRequest("could not start the program: {}"
                                     .format(e), status=500)
            process = self.process
            started = time.time()
            try:
                out, err = process.communicate(timeout=self.time_limit)
                seconds = time.time() - started
            except subprocess.TimeoutExpired:
                self._kill(process)
                process.communicate()
                raise BadRequest("stopped: the time limit of {} s was reached"
                                 .format(self.time_limit), status=504)
            err = err.decode("utf-8", "replace")
            with self.guard:
                cancelled = self.cancelled
            if cancelled:
                raise BadRequest("cancelled", status=409)
            if process.returncode != 0:
                limit_mb = self.memory_bytes // (1024 * 1024)
                if "bad_alloc" in err:
                    raise BadRequest("stopped: the memory limit of {} MB was "
                                     "reached".format(limit_mb), status=507)
                if process.returncode < 0:
                    # Killed by a signal (e.g. a crash when memory ran out).
                    raise BadRequest("the program was stopped by signal {} "
                                     "(it may have reached the memory limit "
                                     "of {} MB)".format(-process.returncode,
                                                        limit_mb),
                                     status=500)
                raise BadRequest("the program failed (exit {}): {}".format(
                    process.returncode, err.strip()[-MAX_STDERR_CHARS:]),
                    status=500)
            return out, err.strip()[-MAX_STDERR_CHARS:], seconds
        finally:
            with self.guard:
                self.process = None
            self.busy.release()


# ---------------------------------------------------------------------------
# The web server
# ---------------------------------------------------------------------------

class Handler(BaseHTTPRequestHandler):
    server_version = "OneSteinerTreeServer/1.0"
    runner = None        # set in main()
    osp_path = None
    okvd_path = None
    port = None

    # --- helpers ---

    def send_bytes(self, status, content_type, data):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(data)

    def send_json(self, status, obj):
        self.send_bytes(status, "application/json",
                        json.dumps(obj).encode("utf-8"))

    def host_is_ours(self):
        # Refuse requests addressed to any other host name; this blocks
        # "DNS rebinding", where another site's name is pointed at 127.0.0.1.
        allowed = ("localhost:{}".format(self.port),
                   "127.0.0.1:{}".format(self.port))
        return self.headers.get("Host", "") in allowed

    def origin_is_ours(self):
        # Browsers send Origin with cross-site POSTs; accept only our own page.
        origin = self.headers.get("Origin", None)
        if origin is None:
            return True
        return origin in ("http://localhost:{}".format(self.port),
                          "http://127.0.0.1:{}".format(self.port))

    def read_json_body(self):
        content_type = self.headers.get("Content-Type", "")
        if content_type.split(";")[0].strip() != "application/json":
            raise BadRequest("requests must be JSON", status=415)
        try:
            length = int(self.headers.get("Content-Length", ""))
        except ValueError:
            raise BadRequest("missing Content-Length", status=411)
        if length < 0 or length > MAX_BODY_BYTES:
            raise BadRequest("request too large", status=413)
        raw = self.rfile.read(length)
        try:
            body = json.loads(raw.decode("utf-8"))
        except ValueError:
            raise BadRequest("the request is not valid JSON")
        if not isinstance(body, dict):
            raise BadRequest("the request must be a JSON object")
        return body

    # --- requests ---

    def do_GET(self):
        if not self.host_is_ours():
            self.send_json(403, {"error": "forbidden"})
            return
        path = self.path.split("?")[0]
        if path in ("/", "/index.html"):
            try:
                with open(PAGE_FILE, "rb") as f:
                    data = f.read()
            except IOError:
                self.send_json(500, {"error": "index.html not found next "
                                              "to server.py"})
                return
            self.send_bytes(200, "text/html; charset=utf-8", data)
        elif path == "/limits":
            self.send_json(200, {
                "minPoints": MIN_POINTS,
                "maxPoints": MAX_POINTS,
                "timeLimitSeconds": self.runner.time_limit,
                "memoryLimitMB": self.runner.memory_bytes // (1024 * 1024),
                "outputModes": sorted(OUTPUT_MODES),   # the page checks its own against these
            })
        else:
            self.send_json(404, {"error": "not found"})

    def do_POST(self):
        if not self.host_is_ours() or not self.origin_is_ours():
            self.send_json(403, {"error": "forbidden"})
            return
        path = self.path.split("?")[0]
        try:
            if path == "/cancel":
                self.send_json(200, {"cancelled": self.runner.cancel()})
            elif path == "/compute":
                body = self.read_json_body()
                args = build_command(body, self.osp_path, self.okvd_path)
                out, warnings, seconds = self.runner.run(args)
                # A quick check that the output is one JSON object. (Not a
                # full parse: for a large output, parsing it here cost about
                # 5 times its size in memory; the page parses it anyway.)
                body = out.strip()
                if not (body.startswith(b"{") and body.endswith(b"}")):
                    raise BadRequest("the program's output is not a JSON "
                                     "object", status=500)
                # {"result": <the program's JSON, unchanged>,
                #  "warnings": "...", "seconds": <the program's running time>}
                data = (b'{"result":' + body + b',"warnings":'
                        + json.dumps(warnings).encode("utf-8")
                        + b',"seconds":'
                        + json.dumps(round(seconds, 3)).encode("utf-8")
                        + b'}')
                self.send_bytes(200, "application/json", data)
            else:
                self.send_json(404, {"error": "not found"})
        except BadRequest as e:
            self.send_json(e.status, {"error": str(e)})

    def log_message(self, fmt, *args):
        sys.stderr.write("[{}] {}\n".format(self.log_date_time_string(),
                                            fmt % args))


class ThreadingServer(socketserver.ThreadingMixIn, HTTPServer):
    # Threads, so a cancel request can arrive while a computation runs.
    daemon_threads = True


def version_key(path):
    # "Name-v2.10-linux-x86_64" -> (2, 10), so v2.10 sorts after v2.9.
    m = re.search(r"-v([0-9.]+)-", os.path.basename(path))
    if not m:
        return ()
    return tuple(int(x) for x in m.group(1).split(".") if x)


def find_program(given, name, option):
    """The program's path: --osp/--okvd if given; else next to server.py,
    under its plain name (a build you copied) or a release download name
    (Name-v2.0-linux-x86_64; the newest version if there are several)."""
    if given:
        candidates = [given]
    else:
        candidates = [os.path.join(HERE, name)]
        releases = glob.glob(os.path.join(HERE, name + "-v*-linux-x86_64"))
        candidates += sorted(releases, key=version_key, reverse=True)
    for path in candidates:
        path = os.path.abspath(path)
        if not os.path.isfile(path):
            continue
        if not os.access(path, os.X_OK):
            # Typical for a file downloaded with a browser.
            sys.exit("error: {} is not executable. Make it executable "
                     "with:\n    chmod +x \"{}\"".format(path, path))
        return path
    sys.exit("error: {} not found.\n"
             "Put it next to server.py: either the release download "
             "({}-v2.0-linux-x86_64) or your own build (make release, then "
             "copy {}),\nor give its path with --{} PATH.".format(
                 name, name, name, option))


def main():
    parser = argparse.ArgumentParser(
        description="Local server for the One Steiner Tree web page.")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--osp", help="path to OneSteinerTreeProblem "
                        "(default: next to server.py)")
    parser.add_argument("--okvd", help="path to OrderKVoronoiD "
                        "(default: next to server.py)")
    parser.add_argument("--time-limit", type=int, default=600,
                        help="seconds per run (default 600)")
    parser.add_argument("--memory-limit", type=int, default=2048,
                        help="MB per run (default 2048)")
    opts = parser.parse_args()

    if not (1024 <= opts.port <= 65535):
        sys.exit("error: --port must be between 1024 and 65535")
    if opts.time_limit < 1 or opts.memory_limit < 64:
        sys.exit("error: --time-limit must be >= 1 and --memory-limit >= 64")
    if not os.path.isfile(PAGE_FILE):
        sys.exit("error: index.html not found next to server.py")

    Handler.osp_path = find_program(opts.osp, "OneSteinerTreeProblem", "osp")
    Handler.okvd_path = find_program(opts.okvd, "OrderKVoronoiD", "okvd")
    Handler.runner = Runner(opts.time_limit, opts.memory_limit)
    Handler.port = opts.port

    # 127.0.0.1 only: not reachable from other computers.
    server = ThreadingServer(("127.0.0.1", opts.port), Handler)
    print("Serving on http://localhost:{} (limits: {} s, {} MB per run). "
          "Press Ctrl+C to stop.".format(opts.port, opts.time_limit,
                                         opts.memory_limit))
    print("Programs: {}\n          {}".format(Handler.osp_path,
                                             Handler.okvd_path))
    sys.stdout.flush()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        Handler.runner.cancel()
        server.server_close()


if __name__ == "__main__":
    main()
