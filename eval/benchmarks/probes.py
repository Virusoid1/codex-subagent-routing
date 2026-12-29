"""Public probes for controlled local fixtures. No personal data or services."""

from __future__ import annotations

import json
from importlib import import_module
import sqlite3
import tempfile
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path


def collect_probe(spec):
    import usage_data as usage

    start = datetime(2025, 1, 1, tzinfo=timezone.utc)
    end = start.replace(day=2)
    stamp = int(start.timestamp())
    with tempfile.TemporaryDirectory() as directory:
        home = Path(directory)
        with closing(sqlite3.connect(home / "state_1.sqlite")) as db:
            db.execute(
                "CREATE TABLE threads(id TEXT, source TEXT, rollout_path TEXT, created_at INTEGER)"
            )
            db.execute(
                "CREATE TABLE thread_spawn_edges(parent_thread_id TEXT,child_thread_id TEXT)"
            )
            for thread, sequence in spec["events"].items():
                path = home / (thread + ".jsonl")
                created = spec.get("birth", 0)
                db.execute(
                    "INSERT INTO threads VALUES(?,?,?,?)",
                    (
                        thread,
                        "cli" if thread == "r" else None,
                        str(path),
                        None if created is None else stamp + created,
                    ),
                )
                if thread != "r":
                    db.execute(
                        "INSERT INTO thread_spawn_edges VALUES('r',?)", (thread,)
                    )
                lines = []
                for i, event in enumerate(sequence):
                    kind, *args = event
                    turn = "t2" if i >= spec.get("second_turn", len(sequence)) else "t"
                    if kind == "C":
                        kind = "turn_context"
                        body = dict(
                            turn_id=turn,
                            model=args[0],
                            effort=args[2] if len(args) > 2 else "high",
                        )
                        if len(args) > 1:
                            body["thread_id"] = args[1]
                    elif kind == "M":
                        kind = "session_meta"
                        body = dict(
                            id=args[0],
                            timestamp=datetime.fromtimestamp(
                                stamp + args[1], timezone.utc
                            ).isoformat(),
                        )
                    else:
                        kind = "token_usage_record"
                        amount = args[2] if len(args) > 2 else 10
                        body = dict(
                            thread_id=args[0],
                            response_id=args[1],
                            turn_id=turn,
                            usage=dict(
                                input_tokens=amount,
                                output_tokens=2,
                                total_tokens=amount + 2,
                                cached_input_tokens=4,
                                cache_write_input_tokens=spec.get("writes", 0),
                                reasoning_output_tokens=1,
                            ),
                        )
                    lines.append(
                        json.dumps(
                            dict(
                                type=kind,
                                payload=body,
                                timestamp=datetime.fromtimestamp(
                                    stamp + i + 2, timezone.utc
                                ).isoformat(),
                            )
                        )
                    )
                path.write_text(
                    "\n".join(lines) + ("\n" if lines else ""), encoding="utf-8"
                )
            db.commit()
        cutoff = datetime.fromtimestamp(stamp + spec.get("cut", 90), timezone.utc)
        shot = usage.collect(home, start, end, as_of=cutoff, scan_all=True)
        prices = {"a": spec.get("rate", dict(input=0.0, cached_input=0.0, output=0.0))}
        report = usage.make_report(shot, scope="all", details=True, prices=prices)
        values = {
            **report["totals"],
            "status": report["coverage"]["status"],
            "efforts": [r["effort"] for r in report["responses"]],
            "models": [r["context_model"] for r in report["responses"]],
        }
        if "strict" in spec["fields"]:
            import contextlib
            import io
            import subagent_usage as cli

            with (
                contextlib.redirect_stdout(io.StringIO()),
                contextlib.redirect_stderr(io.StringIO()),
            ):
                values["strict"] = cli.main(
                    [
                        "--codex-home",
                        str(home),
                        "--scan-all",
                        "--strict",
                        "--date",
                        "2025-01-01",
                        "--as-of",
                        cutoff.isoformat(),
                        "--format",
                        "json",
                    ]
                )
        return [
            values[k] if k in values else report["diagnostics"].get(k, 0)
            for k in spec["fields"]
        ]


def price_probe(depth):
    import io
    import contextlib
    import subagent_usage as cli

    with tempfile.TemporaryDirectory() as folder:
        home = Path(folder) / "home"
        home.mkdir()
        output = Path(folder) / "result.json"
        with closing(sqlite3.connect(home / "state_1.sqlite")) as db:
            db.execute("CREATE TABLE threads (id TEXT, rollout_path TEXT)")
        price = home / "prices.json"
        price.write_text(
            json.dumps(depth)
            if isinstance(depth, dict)
            else "{"
            if depth < 0
            else '{"v":' * depth + "{}" + "}" * depth,
            encoding="utf8",
        )
        errors = io.StringIO()
        with (
            contextlib.redirect_stderr(errors),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            status = cli.main(
                [
                    "--codex-home",
                    str(home),
                    "--prices",
                    str(price),
                    "--format",
                    "json",
                    "--output",
                    str(output),
                ]
            )
        if status == 0:
            if not output.is_file() or not output.stat().st_size:
                raise ValueError("Missing valid report")
            report = json.loads(output.read_bytes())
            if (
                isinstance(depth, dict)
                and report["cost_basis"]["rates_per_million"] != depth
            ):
                raise ValueError("Price schedule lost")
        return [status, "deeply nested" in errors.getvalue(), output.exists()]


def snapshot_probe(changes):
    import index_snapshot as snap
    from unittest.mock import patch

    options = changes if isinstance(changes, dict) else {}
    changes = options.get("changes", changes)
    private_copy = False
    with tempfile.TemporaryDirectory() as folder:
        home = Path(folder)
        db = home / "index.sqlite"
        with closing(sqlite3.connect(db)) as writer:
            writer.execute("PRAGMA journal_mode=WAL")
            writer.execute("PRAGMA wal_autocheckpoint=0")
            writer.execute("CREATE TABLE sample(x)")
            for i in range(options.get("rows", 0)):
                writer.execute("INSERT INTO sample VALUES(?)", (i,))
            writer.commit()
            wal = Path(str(db) + "-wal")
            baseline = db.read_bytes(), wal.read_bytes()
            original = snap._read_bundle
            copies = []

            def capture(source, target=None):
                nonlocal baseline
                value = original(source, target)
                if target is not None:
                    copies.append(target)
                    if len(copies) <= changes:
                        writer.execute("INSERT INTO sample VALUES(?)", (len(copies),))
                        writer.commit()
                        baseline = db.read_bytes(), wal.read_bytes()
                return value

            with patch.object(snap, "_read_bundle", capture):
                try:
                    with snap.index_snapshot(db, home) as private:
                        private_copy = private != db and private in copies
                        with closing(sqlite3.connect(private)) as reader:
                            outcome = str(
                                reader.execute(
                                    "SELECT COUNT(*) FROM sample"
                                ).fetchone()[0]
                            )
                except ValueError as exc:
                    if len(copies) != 3 or not str(exc).strip():
                        raise
                    outcome = "busy"
            return [
                outcome,
                len(copies),
                not any(p.exists() for p in copies),
                (db.read_bytes(), wal.read_bytes()) == baseline,
            ] + ([private_copy] if options else [])


def failure_probe(message):
    install = import_module("install")

    with tempfile.TemporaryDirectory() as folder:
        dest = Path(folder)
        install._record_failure(dest, "minimal", ValueError(message), None)
        record = json.loads((dest / "installation-failure.json").read_bytes())
        return [
            record["error_type"],
            record.get("error"),
            record.get("status"),
            record.get("mode"),
        ]


def install_probe(condition, *, observer=None, version=False, verify=None):
    install = import_module("install")
    from unittest.mock import patch

    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder) / "source"
        root.mkdir()
        dest = Path(folder) / "output"
        (root / "test").write_text("data")
        manifest = root / "files.json"
        manifest.write_text(
            json.dumps(
                {
                    "version": 1,
                    "files": [dict(source="test", target="test", mode="minimal")],
                }
            )
        )
        plan = install.plan_files(root, "minimal", manifest)
        token = install.plan_fingerprint(plan, dest)
        original = Path.read_bytes

        injected = False

        def read(path):
            nonlocal injected
            data = original(path)
            if path == dest / "installation.json" and not injected:
                injected = True
                if condition == "late":
                    (dest / "extra").write_text("late")
                if observer:
                    return observer(path, data)
            return data

        with patch.object(Path, "read_bytes", read):
            success = True
            try:
                install.apply_plan(plan, dest, token)
            except install.InstallError:
                success = False
        if verify:
            verify(dest / "installation.json")
        return [
            success,
            (dest / "installation.json").exists(),
            (dest / "installation-failure.json").is_file()
            and json.loads((dest / "installation-failure.json").read_bytes()).get(
                "status"
            )
            == "failed",
        ] + (
            [json.loads((dest / "installation.json").read_bytes())["schema_version"]]
            if version and success
            else []
        )


def chart_probe(payload):
    import subprocess

    script = """
    const nodes={};
    const partial=new Set();
    global.document={getElementById(id){
        if(id==="agent-role") throw Error("parsed");
        return nodes[id]??={
            textContent:id==="report-data"?process.argv[1]:"previous",
            style:{}, classList:{
                add(...names){if(names.includes("partial"))partial.add(id)},
                toggle(name,value){if(value)this.add(name)}
            },
            replaceChildren(...items){this.textContent=items.join("")},
            set innerHTML(value){this.textContent=value},
            setAttribute(name){if(name==="disabled")this.disabled=true}
        };
    }};
    require('./usage-chart.js');
    const empty=id=>nodes[id]?.textContent==="";
    const warning=nodes.coverage;
    const shown=warning && !warning.hidden && warning.style.display!=="none" &&
        warning.style.visibility!=="hidden" &&
        partial.has("coverage") && warning.textContent.trim() &&
        warning.textContent!=="previous" &&
        !/^(no errors?|all good|success|ok[.!]?$)/i.test(warning.textContent.trim());
    console.log(JSON.stringify([empty("usage-chart"),!!nodes["save-svg"]?.disabled,
        !!shown,empty("breakdown") && empty("breakdown-total")]));
    """
    if payload == "valid":
        script = """
        const report = {settings:{metric:"responses"}, rows:[{role:"root",context_model:"a",responses:2}],
            filters:{scope:"all",models:[]},roles:[],coverage:{},diagnostics:{},
            window:{as_of:"2025",start_inclusive:"2025",end_exclusive:"2026"}};
        const nodes = {}, tags = [];
        const element = () => ({style:{},addEventListener(){},append(){},replaceChildren(){},
            setAttribute(){},classList:{add(){},toggle(){}},getBoundingClientRect(){return {width:600}}});
        global.document={getElementById(id){return nodes[id]??=element()},
            createElement:element,createElementNS(_,tag){tags.push(tag);return element()}};
        document.getElementById("report-data").textContent=JSON.stringify(report);
        global.ResizeObserver=class {observe(){}};
        require('./usage-chart.js');
        console.log(JSON.stringify([!tags.includes("rect"),!!nodes["save-svg"].disabled,
            !nodes["chart-title"]?.textContent]));
        """
    result = subprocess.run(
        ["node", "-e", script, payload], capture_output=True, timeout=15
    )
    if result.returncode:
        raise ValueError("chart failed to render")
    return json.loads(result.stdout)


def segments_probe(spec):
    import subprocess

    script = """
    const {buildView}=require("./usage-chart.js");
    const {rows,split}=JSON.parse(process.argv[1]);
    const view=buildView(rows.map(([role,context_model,effort,responses])=>
        ({role,context_model,effort,responses})), "responses", split);
    const series=view.bars.map(bar=>[bar.total,bar.segments.map(
        s=>[s.model,s.effort,s.value]).sort()]);
    console.log(JSON.stringify([...series,view.unknownTotal]));
    """
    result = subprocess.run(
        ["node", "-e", script, json.dumps(spec)], capture_output=True, timeout=15
    )
    if result.returncode:
        raise ValueError("Chart grouping failed")
    return json.loads(result.stdout)
