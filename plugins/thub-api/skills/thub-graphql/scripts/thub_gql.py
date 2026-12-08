#!/usr/bin/env python3
"""Minimal THub GraphQL client (Python 3 standard library only).

Environment:
  THUB_API_URL    base URL of the server, e.g. https://thub.digitalspace.studio
                  (a full .../api/graphql URL is accepted too)
  THUB_API_TOKEN  personal API token (crm_at_...) or a session access token

Commands:
  query    run a query or mutation, print the JSON response
  introspect  dump the schema (JSON, or SDL with --sdl)
  upload   request an evidence slot, PUT the file, confirm it

The token is never printed. Exit code 1 when the response carries errors.
"""

import argparse
import json
import mimetypes
import os
import sys
import urllib.error
import urllib.request

INTROSPECTION_QUERY = """
query IntrospectionQuery {
  __schema {
    queryType { name } mutationType { name } subscriptionType { name }
    types { ...FullType }
    directives { name description locations args { ...InputValue } }
  }
}
fragment FullType on __Type {
  kind name description
  fields(includeDeprecated: true) {
    name description args { ...InputValue } type { ...TypeRef } isDeprecated deprecationReason
  }
  inputFields { ...InputValue }
  interfaces { ...TypeRef }
  enumValues(includeDeprecated: true) { name description isDeprecated deprecationReason }
  possibleTypes { ...TypeRef }
}
fragment InputValue on __InputValue { name description type { ...TypeRef } defaultValue }
fragment TypeRef on __Type {
  kind name
  ofType { kind name ofType { kind name ofType { kind name ofType { kind name
    ofType { kind name ofType { kind name ofType { kind name } } } } } } }
}
"""

UPLOAD_SLOT = """mutation Slot($r: RequestEvidenceUploadInput!) {
  requestEvidenceUpload(input: $r) { uploadUrl evidence { id } }
}"""

UPLOAD_CONFIRM = """mutation Confirm($id: ID!) {
  confirmEvidenceUpload(id: $id) { id sha256 mediaType duplicate status }
}"""


def endpoint():
    base = os.environ.get("THUB_API_URL", "").strip().rstrip("/")
    if not base:
        sys.exit("THUB_API_URL is not set (e.g. https://thub.digitalspace.studio)")
    if base.endswith("/graphql"):
        return base
    if base.endswith("/api"):
        return base + "/graphql"
    return base + "/api/graphql"


def token():
    tok = os.environ.get("THUB_API_TOKEN", "").strip()
    if not tok:
        sys.exit("THUB_API_TOKEN is not set (issue one on your THub profile → API tokens)")
    return tok


def gql(query, variables=None, timeout=60):
    body = json.dumps({"query": query, "variables": variables or {}}).encode("utf-8")
    req = urllib.request.Request(
        endpoint(),
        data=body,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "Authorization": "Bearer " + token(),
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
    except urllib.error.HTTPError as e:
        raw = e.read()
        if e.code == 401:
            sys.stderr.write("HTTP 401: the token is invalid, revoked, or the session expired\n")
        try:
            return json.loads(raw.decode("utf-8"))
        except ValueError:
            sys.exit(f"HTTP {e.code}: {raw[:300]!r}")
    except urllib.error.URLError as e:
        sys.exit(f"cannot reach {endpoint()}: {e.reason}")
    return json.loads(raw.decode("utf-8"))


def read_text(value, path):
    if path:
        with open(path, encoding="utf-8") as fh:
            return fh.read()
    return value


def parse_vars(value, path):
    text = read_text(value, path)
    if not text:
        return {}
    return json.loads(text)


def emit(result):
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if result.get("errors") else 0


def type_ref(t):
    if t["kind"] == "NON_NULL":
        return type_ref(t["ofType"]) + "!"
    if t["kind"] == "LIST":
        return "[" + type_ref(t["ofType"]) + "]"
    return t["name"]


def args_sdl(args):
    if not args:
        return ""
    parts = []
    for a in args:
        s = f"{a['name']}: {type_ref(a['type'])}"
        if a.get("defaultValue") is not None:
            s += f" = {a['defaultValue']}"
        parts.append(s)
    return "(" + ", ".join(parts) + ")"


def desc(d, indent=""):
    if not d:
        return ""
    return f'{indent}"""{d}"""\n'


def to_sdl(schema):
    """Small SDL printer, good enough to read and grep the schema."""
    out = []
    for t in sorted(schema["types"], key=lambda x: x["name"]):
        name = t["name"]
        if name.startswith("__"):
            continue
        kind = t["kind"]
        block = desc(t.get("description"))
        if kind == "SCALAR":
            if name in ("String", "Int", "Float", "Boolean", "ID"):
                continue
            block += f"scalar {name}\n"
        elif kind in ("OBJECT", "INTERFACE"):
            kw = "type" if kind == "OBJECT" else "interface"
            impl = ""
            if t.get("interfaces"):
                impl = " implements " + " & ".join(i["name"] for i in t["interfaces"])
            block += f"{kw} {name}{impl} {{\n"
            for f in t.get("fields") or []:
                block += desc(f.get("description"), "  ")
                dep = " @deprecated" if f.get("isDeprecated") else ""
                block += f"  {f['name']}{args_sdl(f['args'])}: {type_ref(f['type'])}{dep}\n"
            block += "}\n"
        elif kind == "INPUT_OBJECT":
            block += f"input {name} {{\n"
            for f in t.get("inputFields") or []:
                block += desc(f.get("description"), "  ")
                block += f"  {f['name']}: {type_ref(f['type'])}\n"
            block += "}\n"
        elif kind == "ENUM":
            vals = " ".join(v["name"] for v in t.get("enumValues") or [])
            block += f"enum {name} {{ {vals} }}\n"
        elif kind == "UNION":
            block += f"union {name} = " + " | ".join(p["name"] for p in t["possibleTypes"]) + "\n"
        out.append(block)
    return "\n".join(out)


def cmd_query(a):
    query = read_text(a.query, a.file)
    if not query:
        sys.exit("give a query string or -f FILE")
    return emit(gql(query, parse_vars(a.variables, a.variables_file)))


def cmd_introspect(a):
    result = gql(INTROSPECTION_QUERY)
    if result.get("errors"):
        sys.stderr.write(
            "Introspection refused. It needs a valid token; servers that disable it in "
            "production entirely answer INTROSPECTION_DISABLED. Fall back to the schema file "
            "of the THub repository (apps/api/schema.graphql) if you have access.\n"
        )
        return emit(result)
    schema = result["data"]["__schema"]
    if a.sdl:
        print(to_sdl(schema))
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def cmd_upload(a):
    path = a.path
    size = os.path.getsize(path)
    media = a.media_type or mimetypes.guess_type(path)[0] or "application/octet-stream"
    slot_input = {
        "ownerType": a.owner_type,
        "ownerId": a.owner_id,
        "fileName": os.path.basename(path),
        "sizeBytes": size,
        "claimedMediaType": media,
    }
    if a.label:
        slot_input["label"] = a.label
    slot = gql(UPLOAD_SLOT, {"r": slot_input})
    if slot.get("errors"):
        return emit(slot)
    data = slot["data"]["requestEvidenceUpload"]
    with open(path, "rb") as fh:
        payload = fh.read()
    put = urllib.request.Request(
        data["uploadUrl"], data=payload, method="PUT", headers={"Content-Type": media}
    )
    try:
        with urllib.request.urlopen(put, timeout=300) as resp:
            if resp.status >= 300:
                sys.exit(f"storage refused the file: HTTP {resp.status}")
    except urllib.error.HTTPError as e:
        sys.exit(f"storage refused the file: HTTP {e.code}")
    return emit(gql(UPLOAD_CONFIRM, {"id": data["evidence"]["id"]}, timeout=120))


def _utf8_stdio():
    """Windows consoles and pipes default to a legacy code page (cp1252/cp866), which cannot
    print Cyrillic names and fails with UnicodeEncodeError; always write UTF-8."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass


def main(argv=None):
    _utf8_stdio()
    p = argparse.ArgumentParser(description="THub GraphQL client (stdlib only).")
    sub = p.add_subparsers(dest="cmd", required=True)

    q = sub.add_parser("query", help="run a query or mutation")
    q.add_argument("query", nargs="?", help="GraphQL document (or use -f)")
    q.add_argument("-f", "--file", help="read the document from a file")
    q.add_argument("-v", "--variables", help="variables as a JSON string")
    q.add_argument("-V", "--variables-file", help="variables from a JSON file")
    q.set_defaults(fn=cmd_query)

    i = sub.add_parser("introspect", help="dump the schema (needs a valid token)")
    i.add_argument("--sdl", action="store_true", help="print SDL instead of JSON")
    i.set_defaults(fn=cmd_introspect)

    u = sub.add_parser("upload", help="upload a file as evidence (slot, PUT, confirm)")
    u.add_argument("path")
    u.add_argument("--owner-type", required=True, help="item, sale, offer, cash-transfer, ...")
    u.add_argument("--owner-id", required=True)
    u.add_argument("--label", help="e.g. MAIN, DEFECT, SET, CODE_OR_STAMP, OTHER")
    u.add_argument("--media-type", help="override the guessed media type")
    u.set_defaults(fn=cmd_upload)

    a = p.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
