#!/usr/bin/env python3
"""cac.py: harness-neutral core for the Cross Agent Comparisons skill.

Python 3.9+ standard library only. Field names come from ../schema.json;
harness details (CLI path, status strings, tool names, value encoding) come
from an adapter file in ../adapters/. Nothing here names a harness.

Every write goes to a local append-only outbox (outbox.jsonl) first, then the
adapter pushes it. --dry-run writes nothing anywhere: no outbox, no config,
no store. Scripts never set a verdict (spec 2).

Run 'cac.py --help' or 'cac.py <command> --help'. See SKILL.md and INSTALL.md.
"""
import argparse, datetime, json, os, re, shutil, subprocess, sys, uuid

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCHEMA_FILE = os.path.join(SKILL_DIR, "schema.json")
ADAPTER_DIR = os.path.join(SKILL_DIR, "adapters")
CRED_KEY = re.compile(r"token|secret|password|passwd|api[_-]?key|credential|cookie", re.I)


def die(msg, code=1):
    print(msg, file=sys.stderr)
    sys.exit(code)


def config_dir():
    # Not the skill folder: claude.ai skill cards can't write there and
    # plugin updates overwrite it.
    d = os.environ.get("CAC_CONFIG_DIR")
    if d:
        return d
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.join(os.path.expanduser("~"), ".config")
    return os.path.join(base, "cross-agent-comparisons")


def paths():
    d = config_dir()
    return {"config_dir": d,
            "store": os.path.join(d, "store.json"),
            "agent": os.path.join(d, "agent.json"),
            "outbox": os.path.join(d, "outbox.jsonl")}


def check_no_credentials(obj, where, path=""):
    """Config holds ids and links only. Refuse anything that looks like a secret."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if CRED_KEY.search(k):
                die(f"{where}: key '{path + k}' looks like a credential. Config files hold ids and links only; "
                    f"access goes through each harness's own connector. Remove it and retry.")
            check_no_credentials(v, where, path + k + ".")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            check_no_credentials(v, where, f"{path}{i}.")


def load_json(path, required=True):
    if not os.path.exists(path):
        if required:
            die(f"missing: {path}")
        return None
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    check_no_credentials(data, path)
    return data


def write_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")
    os.replace(tmp, path)


def schema():
    return load_json(SCHEMA_FILE)


def table(schema_, key):
    t = schema_["tables"].get(key)
    if not t:
        die(f"unknown table '{key}' (schema.json has: {', '.join(schema_['tables'])})")
    return t


def load_adapter(name):
    if not name:
        die("no adapter set. Put \"adapter\": \"<name>\" in agent.json or pass --adapter. "
            f"Shipped: {', '.join(sorted(f[:-5] for f in os.listdir(ADAPTER_DIR) if f.endswith('.json')))}. "
            "Use 'manual' when nothing can write to the store.")
    if name == "manual":
        return {"adapter": "manual", "kind": "manual", "encoding": "flat", "parent_key": "data_source_id"}
    p = os.path.join(ADAPTER_DIR, name + ".json")
    if not os.path.exists(p):
        alt = os.environ.get("CAC_ADAPTER_FILE")
        if alt and os.path.exists(alt):
            p = alt
        else:
            die(f"adapter '{name}' not found in {ADAPTER_DIR} (or set CAC_ADAPTER_FILE)")
    return load_json(p)


# ---------------- outbox (append-only JSONL, the local version log) ----------------

def outbox_append(rec):
    p = paths()["outbox"]
    os.makedirs(os.path.dirname(p), exist_ok=True)
    rec = dict(rec, v=1, at=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"))
    with open(p, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def outbox_state():
    """Fold the log: latest event per entry_id, keeping the queued fields."""
    p = paths()["outbox"]
    state = {}
    if not os.path.exists(p):
        return state
    with open(p, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            e = state.setdefault(r["entry_id"], {})
            if r["event"] == "queued":
                e.update(table=r["table"], fields=r["fields"], queued_at=r["at"])
            e["event"] = r["event"]
            e["at"] = r["at"]
            for k in ("row_id", "error"):
                if k in r:
                    e[k] = r[k]
    return state


# ---------------- encoding ----------------

def encode(schema_, table_key, fields, encoding):
    t = table(schema_, table_key)
    props = {}
    for fd in t["fields"]:
        k, name, typ = fd["key"], fd["store_name"], fd["type"]
        if fd.get("set_by") == "user only":
            if k in fields:
                die(f"'{k}' is set by the user only (spec 2); scripts never write it")
            continue
        if k not in fields or fields[k] in (None, ""):
            if fd.get("required"):
                die(f"missing required field '{k}' for table {table_key}")
            continue
        v = fields[k]
        if encoding == "flat":
            if typ == "date":
                props[f"date:{name}:start"] = v
                props[f"date:{name}:is_datetime"] = 0
            elif typ == "relation":
                props[name] = [v]
            else:
                props[name] = v
        elif encoding == "api":
            if typ == "title":
                props[name] = {"title": [{"text": {"content": v}}]}
            elif typ == "text":
                props[name] = {"rich_text": [{"text": {"content": v}}]}
            elif typ == "date":
                props[name] = {"date": {"start": v}}
            elif typ == "relation":
                props[name] = {"relation": [{"id": v}]}
            elif typ == "select":
                props[name] = {"select": {"name": v}}
        else:
            die(f"unknown encoding '{encoding}' (flat or api)")
    unknown = set(fields) - {fd["key"] for fd in t["fields"]}
    if unknown:
        die(f"fields not in schema.json for {table_key}: {', '.join(sorted(unknown))}")
    return props


def payload(schema_, store, adapter, table_key, fields):
    tid = (store or {}).get("tables", {}).get(table_key, {}).get("data_source_id") or f"<{table_key}.data_source_id from store.json>"
    return {"parent": {adapter.get("parent_key", "data_source_id"): tid},
            "pages": [{"properties": encode(schema_, table_key, fields, adapter.get("encoding", "flat"))}]}


# ---------------- adapter transport (cli kind) ----------------

def resolve_cli(adapter):
    for c in adapter["cli"]["candidates"]:
        if c.startswith("$"):
            c = os.environ.get(c[1:], "")
            if not c:
                continue
        if os.path.isabs(c):
            if os.access(c, os.X_OK):
                return c
        else:
            w = shutil.which(c)
            if w:
                return w
    die(f"no CLI found for adapter {adapter['adapter']} (tried {adapter['cli']['candidates']})")


def connected(adapter, text):
    st = adapter["status"]
    if re.search(st["not_connected_regex"], text):
        return False
    return re.search(st["connected_regex"], text) is not None


def run(argv):
    try:
        return subprocess.run(argv, capture_output=True, text=True)
    except OSError as e:
        die(f"could not run {argv[0]}: {e}. If the folder is mounted noexec, copy the CLI elsewhere or set its path.")


def preflight(adapter):
    cli = resolve_cli(adapter)
    p = run([cli] + adapter["status"]["argv"])
    out = (p.stdout or "") + (p.stderr or "")
    if not connected(adapter, out):
        die("store not connected from this harness (status said: " + out.strip()[:300] + "). "
            "Reconnect first (INSTALL.md step 0), or use --dry-run to inspect the payload.")
    return cli


def run_create(adapter, body):
    cli = preflight(adapter)
    argv = [cli] + [a.replace("{tool}", adapter["tools"]["create"]).replace("{json}", json.dumps(body, ensure_ascii=False))
                    for a in adapter["call"]["argv"]]
    p = run(argv)
    out = (p.stdout or "") + (p.stderr or "")
    m = re.search(adapter.get("row_id_regex", r"$^"), out)
    return p.returncode, out, (m.group(0) if m else None)


# ---------------- registration records (agent.json) ----------------

def agent_file():
    return load_json(paths()["agent"], required=False) or {"registrations": []}


def same_reg(r, name, agent_id, account):
    # Exact match on all three. Never substring, never name alone (spec 3).
    return r.get("name") == name and (r.get("agent_id") or "") == (agent_id or "") and (r.get("account") or "") == (account or "")


def resolve_self(af, agent_id=None):
    regs = [r for r in af.get("registrations", []) if r.get("row_id")]
    sid = agent_id or os.environ.get("CAC_AGENT_ID")
    if sid:
        regs = [r for r in regs if r.get("agent_id") == sid]
    if len(regs) == 1:
        return regs[0]["row_id"]
    if not regs:
        die("no registered agent-session with a row id in agent.json"
            + (f" for agent id {sid}" if sid else "") + ". Register first (cac.py register-agent), or pass the Agents row id.")
    die("more than one registered agent-session in agent.json; set CAC_AGENT_ID or pass the Agents row id")


def today(store, af):
    tz = (af or {}).get("time_zone") or (store or {}).get("time_zone")
    if not tz:
        die("no time_zone in store.json or agent.json. Set it (IANA name, e.g. America/Chicago) or pass --date. "
            "The harness clock may be UTC and give the wrong day.")
    from zoneinfo import ZoneInfo
    return datetime.datetime.now(ZoneInfo(tz)).date().isoformat()


# ---------------- commands ----------------

def queue_and_maybe_push(args, schema_, store, af, adapter, table_key, fields, on_sent=None):
    body = payload(schema_, store, adapter, table_key, fields)
    if args.dry_run:
        print(json.dumps({"dry_run": True, "writes": "nothing", "table": table_key, "fields": fields,
                          "adapter": adapter["adapter"], "encoding": adapter.get("encoding"),
                          "payload": body}, indent=2, ensure_ascii=False))
        return
    if not store:
        die("store not installed here: no store.json. Run 'cac.py check-install' and INSTALL.md.")
    outbox_append({"event": "queued", "entry_id": fields["entry_id"], "table": table_key, "fields": fields})
    push_one(adapter, schema_, store, fields["entry_id"], table_key, fields, on_sent)


def push_one(adapter, schema_, store, entry_id, table_key, fields, on_sent=None):
    body = payload(schema_, store, adapter, table_key, fields)
    kind = adapter["kind"]
    if kind == "cli":
        rc, out, row_id = run_create(adapter, body)
        if rc == 0 and row_id:
            outbox_append({"event": "sent", "entry_id": entry_id, "row_id": row_id})
            if on_sent:
                on_sent(row_id)
            print(out.strip())
            print(f"Sent {entry_id} -> row {row_id} (unverified). Fetch the row back, check title and properties, "
                  f"then: cac.py mark-sent {entry_id} --row-id {row_id} --verified")
        else:
            outbox_append({"event": "unknown", "entry_id": entry_id, "error": out.strip()[:2000]})
            print(out.strip())
            die(f"Outcome unknown for {entry_id}: the store may have applied it. Do not retry yet. "
                f"Search the {table_key} table for Entry id = {entry_id}; if a row exists, "
                f"'cac.py mark-sent {entry_id} --row-id <id>'; if you are sure none exists, "
                f"'cac.py mark-failed {entry_id} --kind definite' and push again.")
    else:
        tool = adapter.get("tools", {}).get("create", "<your store's create tool>")
        print(json.dumps({"entry_id": entry_id, "send_with": tool, "arguments": body}, indent=2, ensure_ascii=False))
        print(f"Queued {entry_id}. Send it with your own {tool} call (arguments above), fetch the row back, then: "
              f"cac.py mark-sent {entry_id} --row-id <new row id> --verified"
              + ("" if kind == "mcp" else "  (manual: ask the user to add the row, then record its id the same way)"))


def cmd_config(args):
    p = paths()
    p.update({k + "_exists": os.path.exists(v) for k, v in list(p.items()) if k != "config_dir"})
    p["skill_dir"] = SKILL_DIR
    print(json.dumps(p, indent=2))


def cmd_check_install(args):
    """Cheapest check first. Never reads 'not found' as 'doesn't exist'."""
    s = schema()
    p = paths()
    store = load_json(p["store"], required=False)
    res = {"step1_local_store_json": bool(store)}
    if store:
        res["schema_version_local"] = store.get("schema_version")
        res["schema_version_skill"] = s["schema_version"]
        missing = [t for t in s["tables"] if not store.get("tables", {}).get(t, {}).get("data_source_id")]
        res["tables_missing_ids"] = missing
        res["next"] = ("Step 2: confirm each data_source_id resolves in the store and its columns match schema.json "
                       "(fetch each table). If the schema version differs, do not recreate: offer the user an "
                       "add-only migration (new columns only).")
        if store.get("schema_version") != s["schema_version"]:
            res["schema_mismatch"] = True
    else:
        res["next"] = (f"Step 3: search the store for a page/file named exactly '{s['store_manifest']['title']}'. "
                       "One found: read install_uuid, schema_version and table ids from it and write store.json. "
                       "Two or more: ask the user which install to use. None found: you may lack access, so do not "
                       "conclude the store doesn't exist; ask the user before creating a new one.")
    print(json.dumps(res, indent=2))


def cmd_selftest(args):
    """Gate by a test: run the adapter's own test vectors and encode sample rows."""
    s = schema()
    ok = True
    names = [args.adapter] if args.adapter else sorted(f[:-5] for f in os.listdir(ADAPTER_DIR) if f.endswith(".json"))
    for n in names:
        a = load_adapter(n)
        for t in a.get("tests", []):
            got = connected(a, t["status_output"])
            flag = "ok" if got == t["connected"] else "FAIL"
            ok &= got == t["connected"]
            print(f"{n}: status {t['status_output']!r} -> connected={got} [{flag}]")
        sample_agent = {"name": "Example Agent - test chat", "model": "Example Model", "agent_id": "00000000-0000-4000-8000-000000000001",
                        "account": "example-account", "entry_id": "00000000-0000-4000-8000-0000000000aa"}
        sample_id = {"image_name": "id_20990101-example.jpg", "date_of_id": "2099-01-01", "agent": "00000000-0000-4000-8000-0000000000bb",
                     "agent_guess": "an example guess", "entry_id": "00000000-0000-4000-8000-0000000000cc"}
        for tk, f in (("agents", sample_agent), ("identification", sample_id)):
            props = encode(s, tk, f, a.get("encoding", "flat"))
            want = {fd["store_name"] for fd in s["tables"][tk]["fields"] if fd.get("set_by") != "user only" and fd["key"] in f}
            have = {re.sub(r"^date:(.*):(start|is_datetime)$", r"\1", k) for k in props}
            good = want == have
            ok &= good
            print(f"{n}: encode {tk} ({a.get('encoding')}) -> {sorted(props)} [{'ok' if good else 'FAIL'}]")
    print("selftest passed" if ok else "selftest FAILED")
    sys.exit(0 if ok else 1)


def cmd_preflight(args):
    a = load_adapter(args.adapter or agent_file().get("adapter"))
    if a["kind"] != "cli":
        die(f"adapter {a['adapter']} is kind '{a['kind']}': check the connection with your own tools "
            f"(see {a.get('recipe', 'adapters/README.md')}).")
    print(f"connected via {preflight(a)}")


def cmd_register(args):
    s = schema()
    p = paths()
    store = load_json(p["store"], required=False)
    af = agent_file()
    for r in af["registrations"]:
        if same_reg(r, args.name, args.agent_id, args.account):
            if r.get("row_id"):
                print(f"already registered: '{args.name}' (agent id {args.agent_id or '-'}, account {args.account or '-'}) "
                      f"-> row {r['row_id']}. Not re-registering.")
                return
            die(f"registration for '{args.name}' is already queued as entry {r.get('entry_id')} with no row id yet. "
                f"Finish that one (cac.py outbox; read back by Entry id; mark-sent or mark-failed) instead of creating another.")
    if args.store_checked is None:
        die("Check the shared store first: query the Agents table for rows with this exact Name, Agent id and "
            "Account (the local agent.json only knows this harness). Then re-run with --store-checked none "
            "(you searched and found no match, and had access to search) or --store-checked <row id> (found one: "
            "it is recorded, nothing is created).")
    if args.store_checked != "none":
        if not args.dry_run:
            af["registrations"].append({"name": args.name, "model": args.model, "agent_id": args.agent_id,
                                        "account": args.account, "row_id": args.store_checked, "source": "found in store"})
            write_json(p["agent"], af)
        print(f"recorded existing row {args.store_checked}; nothing created" + (" (dry run: not written)" if args.dry_run else ""))
        return
    adapter = load_adapter(args.adapter or af.get("adapter"))
    fields = {"name": args.name, "model": args.model, "entry_id": str(uuid.uuid4())}
    if args.agent_id:
        fields["agent_id"] = args.agent_id
    if args.account:
        fields["account"] = args.account
    reg = {"name": args.name, "model": args.model, "agent_id": args.agent_id, "account": args.account,
           "entry_id": fields["entry_id"], "row_id": None}

    def on_sent(row_id):
        reg["row_id"] = row_id
        write_json(p["agent"], af)

    if not args.dry_run:
        af["registrations"].append(reg)
        af.setdefault("adapter", adapter["adapter"])
        write_json(p["agent"], af)
    queue_and_maybe_push(args, s, store, af, adapter, "agents", fields, on_sent)


def cmd_append(args):
    s = schema()
    p = paths()
    store = load_json(p["store"], required=False)
    af = agent_file()
    agent_row = resolve_self(af) if args.agent == "self" else args.agent
    adapter = load_adapter(args.adapter or af.get("adapter"))
    fields = {"image_name": args.image_name, "agent": agent_row, "agent_guess": args.guess,
              "date_of_id": args.date or today(store, af), "entry_id": str(uuid.uuid4())}
    if args.notes:
        fields["notes"] = args.notes
    if re.search(r"^(https?:|data:)|[\\/]", args.image_name):
        die("image name only: no paths, links or uploads (specs 2 and 8)")
    queue_and_maybe_push(args, s, store, af, adapter, "identification", fields)


def cmd_push(args):
    s = schema()
    store = load_json(paths()["store"])
    af = agent_file()
    adapter = load_adapter(args.adapter or af.get("adapter"))
    st = outbox_state()
    for eid, e in st.items():
        if e["event"] in ("queued", "failed"):
            if args.dry_run:
                print(json.dumps({"entry_id": eid, "payload": payload(s, store, adapter, e["table"], e["fields"])}, indent=2))
            else:
                push_one(adapter, s, store, eid, e["table"], e["fields"])
        elif e["event"] == "unknown":
            print(f"{eid}: outcome unknown; read back by Entry id before any retry (see mark-sent / mark-failed)")


def cmd_mark(args):
    st = outbox_state()
    if args.entry_id not in st:
        die(f"no outbox entry {args.entry_id}")
    if args.which == "sent":
        outbox_append({"event": "verified" if args.verified else "sent", "entry_id": args.entry_id, "row_id": args.row_id})
        e = st[args.entry_id]
        if e["table"] == "agents":
            p = paths()
            af = agent_file()
            for r in af["registrations"]:
                if r.get("entry_id") == args.entry_id:
                    r["row_id"] = args.row_id
            write_json(p["agent"], af)
    else:
        outbox_append({"event": "failed" if args.kind == "definite" else "unknown", "entry_id": args.entry_id,
                       "error": args.error or ""})
    print("recorded")


def cmd_outbox(args):
    print(json.dumps(outbox_state(), indent=2, ensure_ascii=False))


def main():
    ap = argparse.ArgumentParser(prog="cac.py", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("config", help="show config paths").set_defaults(fn=cmd_config)
    sub.add_parser("check-install", help="is the store already installed? (cheapest check first)").set_defaults(fn=cmd_check_install)
    t = sub.add_parser("selftest", help="run adapter test vectors and encode sample rows; no writes")
    t.add_argument("--adapter"); t.set_defaults(fn=cmd_selftest)
    t = sub.add_parser("preflight", help="positive connection check (cli adapters)")
    t.add_argument("--adapter"); t.set_defaults(fn=cmd_preflight)
    t = sub.add_parser("register-agent", help="register this agent-session once (spec 3)")
    t.add_argument("--name", required=True); t.add_argument("--model", required=True)
    t.add_argument("--agent-id"); t.add_argument("--account")
    t.add_argument("--store-checked", help="'none' after searching the shared Agents table, or the row id you found")
    t.add_argument("--adapter"); t.add_argument("--dry-run", action="store_true"); t.set_defaults(fn=cmd_register)
    t = sub.add_parser("append-identification", help="log one guess: image name, agent, guess (spec 5)")
    t.add_argument("image_name"); t.add_argument("agent", help="'self' or an Agents row id"); t.add_argument("guess")
    t.add_argument("--date"); t.add_argument("--notes"); t.add_argument("--adapter")
    t.add_argument("--dry-run", action="store_true"); t.set_defaults(fn=cmd_append)
    t = sub.add_parser("push", help="send queued outbox entries"); t.add_argument("--adapter")
    t.add_argument("--dry-run", action="store_true"); t.set_defaults(fn=cmd_push)
    t = sub.add_parser("mark-sent", help="record a row id after you sent or found the row")
    t.add_argument("entry_id"); t.add_argument("--row-id", required=True); t.add_argument("--verified", action="store_true")
    t.set_defaults(fn=cmd_mark, which="sent")
    t = sub.add_parser("mark-failed", help="record a failed or ambiguous send")
    t.add_argument("entry_id"); t.add_argument("--kind", choices=["definite", "unknown"], required=True); t.add_argument("--error")
    t.set_defaults(fn=cmd_mark, which="failed")
    sub.add_parser("outbox", help="show the latest state of each outbox entry").set_defaults(fn=cmd_outbox)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
