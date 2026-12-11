"""Check Workday Extend page files (.pmd) for mistakes that build cleanly and then fail, or quietly do nothing, in the tenant.

    python pmd_lint.py page.pmd [more.pmd ...] [module.script ...] [--amd app.amd]

Every rule here was reproduced on a development tenant first: the page was deployed, the failure was seen, and the
message in App Builder > App Logs > Debug Logs was read. The rules are deliberately few. A finding says what will
happen and what to change. Nothing is sent anywhere; the files are only read.

Exit code 1 when any finding is an error (the page or a script will fail), 0 otherwise.

Rules
  hidden-dependency   an endpoint url calls a page-script function that reads another endpoint inside itself, so the
                      page cannot see the dependency and builds the url before the other call has answered
  onload-widget       the page onLoad script touches a widget; widgets do not exist yet when onLoad runs
  forward-reference   a widget's load-time property reads a widget declared further down the page
  view-widget-read    on a view page a widget's property reads another widget; the page fails to open with "Unknown
                      Variable found", and Validate reports nothing
  unknown-widget      an event script calls a method on an id that is not on the page; the whole script is cancelled
  dead-sort           a sortable column whose cell is wrapped in a section or fieldSet gets no sort or filter menu
  button-script       a button with onClick, or without a task reference, is refused or ignored by the build
  hidden-selection    an instanceList has selectedValues but an empty values list, so the saved value is not shown
  ticked-over-hidden  a checkBox starts ticked while the section its onChange shows starts hidden
  unknown-provider    an endpoint baseUrlType is not in the AMD dataProviders (needs --amd)
  dropped-query       an outbound endpoint with GET carries its parameters in the url; everything after the question
                      mark is dropped and the call leaves without them
  buried-error-detail responseErrorDetail sits inside an outbound endpoint, where it is ignored and the user sees only
                      the generic failure text
  reserved-id         a widget id is a word the script language keeps for itself (lt, eq, not, if ...); a script that
                      names the widget does not parse. This one rule was measured with App Builder's Validate, which
                      reports the parsing error before any deploy
  reserved-name       the same words as an inbound endpoint name or a grid rowVariableName: a script that reads the
                      name does not parse. An endpoint named true or null validates and is then never reached, because
                      the script reads the word as the value. Measured with Validate, like reserved-id
  click-script        onClick on an input widget, a section, a grid, an image or an externalLink is an invalid
                      property and never runs. Measured with Validate, which accepts onClick on a pageActionButton
  dead-event          an event name the widget type does not have: onEnter, onBlur, onFocus, onLoad, onSelect or
                      onKeyUp on an input widget, onRowAdded or onRowRemoved on a grid (the names are onRowAdd and
                      onRowRemove), onChange on an image, externalLink or column. Measured with Validate
  endpoint-body       an inbound endpoint carries body, data, payload or requestBody; each is an invalid property and
                      nothing is sent from it. The documented way is onSend returning the map. Measured with Validate
  uploader-value      a fileUploader's onFileAdd script reads self.value; the uploader has no such property, the
                      script stops with "Property Error found: value" and the widget error blocks the page's submit
  invoke-not-deferred a script calls invoke() on an inbound endpoint that is not deferred; the script stops with
                      "Unknown Function call: .invoke()" after any earlier call in it has already been sent
  deferred-data       a script calls invoke() on a deferred endpoint and then reads the endpoint's data property; there
                      is none ("Property Error found: data"), the response is the value invoke() returns
  row-event           a grid's onRowSelect or onRowAdd script reads event; there is none in either ("Unknown Variable
                      found: event"), and a failing onRowAdd also stops the row from being added
  cell-path           a script reads childrenMap.<column>.childrenMap on a column whose cell is not a fieldSet; the
                      script stops with "Property Error found: childrenMap". The cell's value is childrenMap.<column>.value
  script-value        the page's script block declares a variable that is not a function; the page then fails on load
                      with a Page Error and no Debug Log line, although Validate and the deploy both pass
  offset-from-address a query endpoint that runs on load takes its offset from the page address; Workday's query service
                      refuses an offset until the first page of that query has been read, so a page opened straight at
                      a later offset shows an empty grid
  param-sum           a script adds a number to a query parameter; the parameter is text, so offset=2 plus 2 gives 22
  inbound-method      an inbound endpoint has httpMethod DELETE, PATCH or PUT; invoke() on it stops the script with
                      "Http method DELETE from inbound endpoint ... is not supported" and nothing is sent
  batch-uri           a batch subrequest's relativeUri starts with a slash or with apps/. The first refuses the whole
                      batch, the second fails the subrequest with "No 'service' or invalid 'service' found in URL".
                      Measured against the batch API with an API client, not from a deployed page
  row-scope           an outbound endpoint reads a grid's rowVariableName or indexVariableName; both exist only
                      while the grid draws its rows, so Submit fails with "Unknown Variable found". Read the cell
                      instead: grid.getRows()[n].childrenMap.<columnId>.value
  unknown-method      a script calls a method the script language does not have (toLowerCase, toUpperCase,
                      includes, charAt, substr, slice) or reads .length as a property; the build passes and the
                      script stops with "Unknown Function call" or "Property Error found: length". The one rule
                      that also reads script modules (.script), where the log names the call into the module
                      and not the call that is unknown
"""

from __future__ import annotations

import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

SCRIPT = re.compile(r"<%(.*?)%>", re.S)
STRINGS = re.compile(r"'(?:\\.|[^'\\])*'|\"(?:\\.|[^\"\\])*\"")
TEMPLATE = re.compile(r"`(?:\\.|[^`\\])*`", re.S)
TEMPLATE_HOLE = re.compile(r"\{\{(.*?)\}\}", re.S)
NAME = re.compile(r"(?<![\w.:$])([A-Za-z_]\w*)")
FUNCTION = re.compile(r"(?:var|let|const)\s+([A-Za-z_]\w*)\s*=\s*function\s*\(([^)]*)\)\s*\{", re.S)
LOCAL = re.compile(r"(?:var|let|const)\s+([A-Za-z_]\w*)")
LAMBDA = re.compile(r"(?:\(([^()]*)\)|([A-Za-z_]\w*))\s*=>")
METHOD = re.compile(r"(?<![\w.:$])([A-Za-z_]\w*)\.(setVisible|setValue|setValues|setEnabled|setRequired|setLabel|setRows)\s*\(")
ASSIGN = re.compile(r"(?<![\w.:$])([A-Za-z_]\w*)\.(visible|enabled|required|value|label)\s*=(?!=)")
SHOWN = re.compile(r"([A-Za-z_]\w*)\.setVisible\s*\(\s*self\.value\s*\)")
EVENTS = ("onChange", "onClick", "onEnter", "onRowAdded", "onRowRemoved", "onSelect", "onRowAdd", "onRowRemove", "onFileAdd", "onFileRemove",
          "onRowSelect", "onSearch", "onPanelAdd", "onPanelRemove")
LOAD_TIME = ("value", "visible", "enabled", "required", "label", "values", "selectedValues", "selectedValuesAndDescriptors", "rows", "render")
WRAPPERS = ("section", "fieldSet")
# Validate answered "Parsing Error" for a script naming a widget with each of these ids, and "reserved keyword" for the
# last two. Tried and NOT refused, so not listed: in, is, instanceof, true, null, this, matches, contains.
UNPARSED_IDS = ("lt", "gt", "le", "ge", "eq", "ne", "and", "or", "not", "empty", "div", "mod", "var", "function", "return", "if", "new")
BUILT_IN_IDS = ("self", "site")
# An inbound endpoint with one of these names validates, and Validate then says it is "declared but never used" although
# a widget reads <% true.data %>: the word is read as the value.
LITERAL_NAMES = ("true", "null")
# Validate: "You defined an invalid property in tag ...: onClick" for each of these; a button is judged by button-script.
NO_CLICK = ("text", "textArea", "number", "date", "currency", "time", "checkBox", "dropdown", "instanceList", "radioGroup",
            "richText", "hidden", "image", "externalLink", "fileUploader", "section", "fieldSet", "grid", "title", "column")
# Validate, same day, two probe pages: every event name tried on every widget type above. What each type accepted:
# onChange on all of them except image, externalLink and column; onFileAdd and onFileRemove on a fileUploader; onRowAdd
# and onRowRemove on a grid. Everything else below was an invalid property wherever it was tried.
DEAD_EVENTS = ("onEnter", "onBlur", "onFocus", "onLoad", "onSelect", "onKeyUp")
DEAD_GRID_EVENTS = ("onRowAdded", "onRowRemoved", "onRowSelected", "onSort", "onAdd", "onRemove")
NO_CHANGE = ("image", "externalLink", "column")
# Validate: invalid property on an inbound endpoint for each of these.
BODY_GUESSES = ("body", "data", "payload", "requestBody", "bodyExpression", "parameters")
SELF_VALUE = re.compile(r"(?<![\w.:$])self\.value(?!\w)")
# Deployed: reading event in either of these stops the script with "Unknown Variable found: event".
NO_EVENT_OBJECT = ("onRowSelect", "onRowAdd")
CELL_OF_CELL = re.compile(r"\.childrenMap\.([A-Za-z_]\w*)\.childrenMap\b")
DECLARED = re.compile(r"(?<![\w.$])(?:var|let|const)\s+([A-Za-z_]\w*)\s*=\s*(function\b)?")
# What follows a quoted text ending in "offset=", up to the next quoted text: the expression that supplies the offset.
OFFSET_VALUE = re.compile(r"offset=['\"]\s*\+([^'\"]*)")
ADDRESS_VALUE = re.compile(r"(?<![\w.$])queryParams\.([A-Za-z_]\w*)")
PARAM_SUM = re.compile(r"(?<![\w.$])queryParams\.([A-Za-z_]\w*)\s*\+\s*\d|(?<![\w.])\d+\s*\+\s*queryParams\.([A-Za-z_]\w*)")


# Bench X1 and X2, 8 December 2026: each call alone on a pageActionButton. Every name on the left stopped the script
# with "Unknown Function call: .<name>(...)"; what is on the right ran on the same page. The build accepted all of them.
UNKNOWN_METHODS = {
    "toLowerCase": "lowerCase() returned the lower case text",
    "toLower": "lowerCase() returned the lower case text",
    "toUpperCase": "upperCase() returned the upper case text",
    "toUpper": "upperCase() returned the upper case text",
    "includes": "contains() answered true on a text and on a list",
    "charAt": "substringBefore() and substringAfter() ran, and substring(-2) returned the last two characters",
    "substr": "substringBefore() and substringAfter() ran, and substring(-2) returned the last two characters",
    "slice": "substringBefore() and substringAfter() ran, and substring(-2) returned the last two characters",
}
UNKNOWN_CALL = re.compile(r"\.(" + "|".join(sorted(UNKNOWN_METHODS, key=len, reverse=True)) + r")\s*\(")
# 'abc'.length and ['a', 'b'].length both stopped with "Property Error found: length"; length() and size() ran.
LENGTH_PROPERTY = re.compile(r"\.length\b(?!\s*[(=\w])")


@dataclass(frozen=True)
class Finding:
    severity: str  # "error": the page or script fails. "warning": it runs but does not do what was meant.
    rule: str
    where: str
    message: str

    def line(self, page: str) -> str:
        return f"{self.severity:7} {self.rule:19} {page}: {self.where}: {self.message}"


# The opening of a relativeUri value in a script: 'relativeUri': '/...' or "relativeUri": "apps/..." (any letter case).
_RELATIVE_URI = re.compile(r"""['"]relativeUri['"]\s*:\s*(['"])(/|apps/)""", re.IGNORECASE)


def listed(names: list[str]) -> str:
    quoted = [f"'{name}'" for name in names]
    return ("widget " + quoted[0]) if len(quoted) == 1 else ("widgets " + ", ".join(quoted[:-1]) + " and " + quoted[-1])


def read(path: str) -> dict:
    """A page or AMD file. App Builder writes scripts across several lines inside one string, so be lenient."""
    return json.loads(Path(path).read_text(encoding="utf-8"), strict=False)


def scripts_in(value: Any) -> list[str]:
    """The script bodies of one property value. A plain string with no markers carries no script."""
    return SCRIPT.findall(value) if isinstance(value, str) else []


def all_scripts(value: Any) -> list[str]:
    """Every script body anywhere in the page, whatever property holds it."""
    if isinstance(value, dict):
        return [s for item in value.values() for s in all_scripts(item)]
    if isinstance(value, list):
        return [s for item in value for s in all_scripts(item)]
    return scripts_in(value)


def code_only(script: str) -> str:
    """The script with quoted text removed, keeping what a backtick template interpolates."""
    holes: list[str] = []

    def keep(match: re.Match[str]) -> str:
        holes.extend(TEMPLATE_HOLE.findall(match.group(0)))
        return " "

    without_templates = TEMPLATE.sub(keep, script)
    return STRINGS.sub(" ", without_templates) + " " + " ".join(holes)


def names_in(script: str) -> set[str]:
    return set(NAME.findall(code_only(script)))


def locals_of(script: str) -> set[str]:
    code = code_only(script)
    found = set(LOCAL.findall(code))
    for group, single in LAMBDA.findall(code):
        found.update(part.strip() for part in (group or single).split(",") if part.strip())
    for _, params in FUNCTION.findall(code):
        found.update(part.strip() for part in params.split(",") if part.strip())
    return found


def function_bodies(script: str) -> dict[str, tuple[set[str], str]]:
    """Each function declared in a page script: its parameter names and its body."""
    out: dict[str, tuple[set[str], str]] = {}
    for match in FUNCTION.finditer(script):
        depth, index = 1, match.end()
        while index < len(script) and depth:
            depth += {"{": 1, "}": -1}.get(script[index], 0)
            index += 1
        params = {part.strip() for part in match.group(2).split(",") if part.strip()}
        out[match.group(1)] = (params, script[match.end():index - 1])
    return out


def top_level_values(script: str) -> list[str]:
    """Names a script declares outside every function with a value that is not a function, in the order written."""
    code = code_only(script)
    depth_at, depth = [], 0
    for char in code:
        depth_at.append(depth)
        depth += {"{": 1, "}": -1}.get(char, 0)
    return [m.group(1) for m in DECLARED.finditer(code) if depth_at[m.start()] == 0 and not m.group(2)]


def method_findings(scripts: list[str], in_module: bool = False) -> list[Finding]:
    """unknown-method, for page scripts and for a script module. One finding per name, in the order first written."""
    code = " ".join(code_only(script) for script in scripts)
    module = (" A page that calls this module gets the error on its own call into the module, and the log does not "
              "name this one." if in_module else "")
    findings: list[Finding] = []
    for name in dict.fromkeys(UNKNOWN_CALL.findall(code)):
        findings.append(Finding(
            "error", "unknown-method", f"method {name}",
            f"a script calls .{name}(), which the script language does not have. The build passes and the script "
            f"stops with \"Unknown Function call: .{name}(...)\". On the test page {UNKNOWN_METHODS[name]}.{module}"))
    if LENGTH_PROPERTY.search(code):
        findings.append(Finding(
            "error", "unknown-method", "property length",
            "a script reads .length as a property. On a text and on a list that stopped the script with \"Property "
            f"Error found: length\". length() ran on a text and size() ran on both.{module}"))
    return findings


def lint_module(source: str) -> list[Finding]:
    """A script module (.script) is plain script with no markers. Only unknown-method is judged in it."""
    return method_findings([source], in_module=True)


def walk(node: Any, path: str, out: list[tuple[str, dict]], row_names: set[str]) -> None:
    """Every widget in document order, with a readable path. Collects grid row variable names on the way."""
    if isinstance(node, dict):
        if "type" in node:
            label = node.get("id") or node.get("columnId") or node["type"]
            path = f"{path} > {label}" if path else str(label)
            out.append((path, node))
            for key in ("rowVariableName", "indexVariableName"):
                if node.get(key):
                    row_names.add(node[key])
        for value in node.values():
            walk(value, path, out, row_names)
    elif isinstance(node, list):
        for item in node:
            walk(item, path, out, row_names)


def lint(page: dict, amd: dict | None = None) -> list[Finding]:
    findings: list[Finding] = []
    widgets: list[tuple[str, dict]] = []
    row_names: set[str] = set()
    walk(page.get("presentation", {}), "", widgets, row_names)
    order = {node["id"]: index for index, (_, node) in enumerate(widgets) if node.get("id")}
    by_id = {node["id"]: node for _, node in widgets if node.get("id")}
    outbound_data = page.get("outboundData") if isinstance(page.get("outboundData"), dict) else {}
    outbound = [e for e in list(page.get("outboundEndPoints", [])) + list(outbound_data.get("outboundEndPoints", []))
                if isinstance(e, dict) and e.get("type") != "outboundVariable"]
    endpoints = [e for e in page.get("endPoints", []) if isinstance(e, dict)] + outbound
    endpoint_names = {e["name"] for e in endpoints if e.get("name")}
    page_script = " ".join(scripts_in(page.get("script")))
    functions = function_bodies(page_script)

    # script-value: six deployed edit pages, 6 December 2026. "<% var first = 'xy'; var getFirst = function() {...}; %>"
    # in the page's script block gave a Page Error on load whether or not anything read first, with no Debug Log line;
    # so did "var fee = 75;". The same page with functions only loaded. Validate said "No Validation Issues" for both.
    # Only a text and a number were deployed; a list or a map at the top of the block is reported on the same reading
    # of Workday's wording ("A script block contains custom function declarations"), not from a deploy.
    for name in top_level_values(page_script):
        findings.append(Finding(
            "error", "script-value", f"page script, {name}",
            f"the script block declares '{name}' with a value that is not a function. The page fails on load with a Page "
            f"Error and no line in the Debug Logs, and Validate does not report it. A script block holds function "
            f"declarations only: write var {name} = function() {{ return ...; }}; and call {name}()."))

    # hidden-dependency: the url names a function, and only the function's body names the other endpoint.
    for endpoint in endpoints:
        named_here = set()
        for key in ("url", "exclude", "baseUrlType"):
            for script in scripts_in(endpoint.get(key)):
                named_here |= names_in(script)
        for script in scripts_in(endpoint.get("url")):
            for function in names_in(script) & set(functions):
                params, body = functions[function]
                hidden = (names_in(body) & endpoint_names) - params - named_here - {endpoint.get("name")}
                for other in sorted(hidden):
                    findings.append(Finding(
                        "error", "hidden-dependency", f"endpoint {endpoint.get('name')}",
                        f"url calls {function}(), which reads endpoint '{other}' inside itself. The page orders calls "
                        f"from what the url expression names, so this url is built before '{other}' has answered and "
                        f"the page fails with \"Unknown Variable found: {other}\". Pass the value in instead: "
                        f"{function}({other}.<field>)."))

    for endpoint in outbound:
        # dropped-query: seen in the gateway log, the same url kept its query string on an inbound endpoint and on a POST.
        url = endpoint.get("url")
        if str(endpoint.get("httpMethod", "")).upper() == "GET" and isinstance(url, str) and "?" in url:
            findings.append(Finding(
                "warning", "dropped-query", f"endpoint {endpoint.get('name')}",
                "is an outbound GET with parameters in the url. An outbound GET drops everything after the question "
                "mark, so the call leaves without them. Put each parameter in values (outboundPath is the parameter "
                "name), or make it an inbound endpoint with deferred true and start it with "
                f"{endpoint.get('name')}.invoke()."))
        # buried-error-detail: the block is only read on outboundData, beside outboundEndPoints.
        if "responseErrorDetail" in endpoint and "responseErrorDetail" not in outbound_data:
            findings.append(Finding(
                "warning", "buried-error-detail", f"endpoint {endpoint.get('name')}",
                "has responseErrorDetail inside the endpoint. There it is ignored and a failed call shows only "
                "\"A failure occurred while processing your request\". Move the block to outboundData, beside "
                "outboundEndPoints, to show the service's own message."))

    # row-scope: Bench Y1 and Y2, 8 December 2026 (forum topic 51282). A grid with rowVariableName r and
    # indexVariableName idx showed idx in a cell (0, 1, 2). An outbound onSend that read idx stopped Submit with
    # "Exception thrown while processing 'onSend' event of endpoint with name 'direct' ... Unknown Variable found: idx",
    # and one that read r.employeeID with "Unknown Variable found: r.employeeID". Validate and the build passed both.
    # g.rows[2].childrenMap.ordCol.value and g.getRows()[2].childrenMap.ordCol.value each saved 2.
    for endpoint in outbound:
        for script in all_scripts(endpoint):
            loose = sorted((names_in(script) & row_names) - locals_of(script) - set(by_id) - endpoint_names)
            if loose:
                findings.append(Finding(
                    "error", "row-scope", f"outbound endpoint {endpoint.get('name')}",
                    f"reads {', '.join(loose)}, a grid's row or index variable. Those exist only while the grid draws "
                    f"its rows; at Submit the script stops with \"Unknown Variable found: {loose[0]}\", although "
                    "Validate and the build pass. Keep the value in a cell and read the cell here: "
                    "grid.getRows()[n].childrenMap.<columnId>.value."))
                break

    # inbound-method: two deployed edit pages, 7 December 2026. A deferred endpoint with httpMethod DELETE on the app's
    # own business object, invoked from a pageActionButton and from a fileUploader's onFileRemove: the script stopped
    # at the invoke, the page showed "1 Error", the row was still there, and App Logs said "UnsupportedOperationException:
    # Http method DELETE from inbound endpoint delOne is not supported". The second page did the same with PATCH and
    # with PUT from buttons and got the same line with those methods; no such call reached the gateway log. Deferred
    # POST endpoints worked, and the build passed every time. An endpoint that is not deferred was not deployed with
    # these methods; it is reported on the wording of the message, which names the method and not invoke().
    for endpoint in page.get("endPoints", []):
        method = str(endpoint.get("httpMethod", "")).upper() if isinstance(endpoint, dict) else ""
        if method in ("DELETE", "PATCH", "PUT"):
            findings.append(Finding(
                "error", "inbound-method", f"endpoint {endpoint.get('name')}",
                f"is an inbound endpoint with httpMethod {method}. The build accepts it, and invoke() on it then stops the "
                f"script with \"Http method {method} from inbound endpoint {endpoint.get('name')} is not supported\"; nothing "
                "is sent. An inbound endpoint sends GET or POST. Send this call as an outbound endpoint, which runs when "
                "the page is submitted, or invoke a deferred POST to an orchestration that makes the call."))

    # batch-uri: the tenant's batch API called with an API client, 10 December 2026, GET subrequests only. relativeUri
    # "staffing/v7/workers?limit=1" answered 200; "<appId>/v1/<collection>" reached the app's service; the same with
    # "apps/" in front came back as a 400 on the subrequest, code S25, "No 'service' or invalid 'service' found in URL.
    # Expecting: /{service}", while the batch itself answered 200; any relativeUri with a leading slash had the whole
    # batch refused, 400 S25 "Invalid 'relativeUri' attribute (URI format might be incorrect) at: '/'". Not deployed
    # on a page: the rule reads the text a page would send.
    for endpoint in endpoints:
        if "batch" not in str(endpoint.get("baseUrlType", "")).lower():
            continue
        starts = {m.group(2) for script in all_scripts(endpoint) for m in _RELATIVE_URI.finditer(script)}
        for start in sorted(starts):
            if start == "/":
                said = ("starts with a slash. The batch API refuses the whole batch with \"Invalid 'relativeUri' attribute "
                        "(URI format might be incorrect) at: '/'\", so no subrequest runs. Start with the service name.")
            else:
                said = ("starts with apps/. The batch call answers 200 and the subrequest inside it fails with \"No "
                        "'service' or invalid 'service' found in URL\". The first part of relativeUri is the service "
                        "itself; for the app's own business objects that is the app's reference ID, without apps/. "
                        "Read each subrequest's status in the answer: the outer call does not fail.")
            findings.append(Finding("error", "batch-uri", f"endpoint {endpoint.get('name')}", f"builds a relativeUri that {said}"))

    # endpoint-body: Validate on a deferred inbound POST carrying each guess. onSend and values were accepted; onSend
    # is the documented one (Reference: PMD Scripting Events), values on an inbound POST is not documented or measured.
    for endpoint in page.get("endPoints", []):
        guesses = [key for key in BODY_GUESSES if isinstance(endpoint, dict) and key in endpoint]
        if guesses:
            findings.append(Finding(
                "warning", "endpoint-body", f"endpoint {endpoint.get('name')}",
                f"has {', '.join(guesses)}, which Validate reports as an invalid property on an inbound endpoint, so "
                "nothing is sent from it. Workday's events reference gives the body of a POST inbound endpoint with "
                "onSend, a script that returns the map to send."))

    # reserved-id: the word wins over the widget, so "lt.setValue(1)" is read as a comparison with nothing on its left.
    every_script = " ".join(all_scripts(page))

    # invoke-not-deferred and deferred-data: one deployed page, 5 December 2026, Debug Logs. A button script that called
    # getComments.invoke() on a plain inbound GET stopped with "Unknown Function call: .invoke()" after its POST had
    # already been sent; with a deferred GET, "var fresh = reloadComments.invoke(); grid.setRows(fresh.data)" redrew
    # the grid, and "reloadComments.invoke(); grid.setRows(reloadComments.data)" stopped with "Property Error found:
    # data". Validate reported nothing for any of them.
    every_code = code_only(every_script)
    for endpoint in page.get("endPoints", []):
        name = endpoint.get("name") if isinstance(endpoint, dict) else None
        if not name:
            continue
        is_deferred = endpoint.get("deferred") in (True, "true")
        where = rf"(?<![\w.:$]){re.escape(name)}\s*\.\s*"
        if not is_deferred and re.search(where + r"invoke\s*\(", every_code):
            findings.append(Finding(
                "error", "invoke-not-deferred", f"endpoint {name}",
                f"a script calls {name}.invoke(), and {name} is not deferred. Only an endpoint with deferred true has "
                "invoke(); the script stops there with \"Unknown Function call: .invoke()\", and any call the same "
                "script made before that line has already been sent. To load the same data again from a script, add a "
                f"second endpoint with the same url and deferred true, and read what its invoke() returns."))
        # Only the measured case: the same script starts the call and then reads the property.
        if is_deferred and any(re.search(where + r"invoke\s*\(", code) and re.search(where + r"data(?!\w)", code)
                               for code in map(code_only, all_scripts(page))):
            findings.append(Finding(
                "error", "deferred-data", f"endpoint {name}",
                f"a script calls {name}.invoke() and then reads {name}.data. The call leaves no data property on a "
                "deferred endpoint; the script stops with \"Property Error found: data\". The response is what "
                "invoke() returns: "
                f"var result = {name}.invoke(); then result.data."))

    # offset-from-address and param-sum: one deployed edit page, 7 December 2026, and the same query through the API.
    # The load endpoint's url was 'data?limit=2&offset=' + (empty queryParams.offset ? '0' : queryParams.offset) + ...
    # Opened first with offset=2 in the address the page loaded and the grid said "No Data"; the API gave the reason,
    # 500 S24 "Requests with offsets need to be run after an initial request without an offset". Opened with offset=0
    # and then again with offset=2, rows 3 and 4 were there. A deferred endpoint with the same query text, invoked from
    # a button with a growing offset after the page had loaded the first page, paged without trouble, so a deferred
    # endpoint is not reported. Only a query endpoint was measured, so only a query endpoint is reported.
    for endpoint in page.get("endPoints", []):
        if not isinstance(endpoint, dict) or endpoint.get("deferred") in (True, "true"):
            continue
        if "wql" not in str(endpoint.get("baseUrlType", "")).lower():
            continue
        for script in scripts_in(endpoint.get("url")):
            taken = [name for part in OFFSET_VALUE.findall(script) for name in ADDRESS_VALUE.findall(part)]
            if taken:
                findings.append(Finding(
                    "warning", "offset-from-address", f"endpoint {endpoint.get('name')}",
                    f"runs on load and takes its offset from the page address (queryParams.{taken[0]}). Workday's query "
                    "service refuses an offset for a query until the first page of that same query has been read (500, "
                    "S24, \"Requests with offsets need to be run after an initial request without an offset\"), so a "
                    "page opened straight at a later offset shows an empty grid, or fails without bestEffort. Read the "
                    "first page on load, and fetch later pages from a button with a deferred endpoint that has the "
                    "same query text."))
                break

    # In the same deploy a button logged queryParams.offset + 2 with offset=2 in the address: the log said 22.
    summed = sorted({a or b for code in map(code_only, all_scripts(page)) for a, b in PARAM_SUM.findall(code)})
    for name in summed:
        findings.append(Finding(
            "warning", "param-sum", f"query parameter {name}",
            f"a script adds a number to queryParams.{name}. A query parameter is text, so the number is joined on the "
            f"end: with {name}=2 in the address, queryParams.{name} + 2 gave 22. Keep the running number in a number "
            "widget and add to that."))
    for path, node in widgets:
        widget_id = node.get("id")
        if widget_id in BUILT_IN_IDS:
            findings.append(Finding(
                "error", "reserved-id", path,
                f"has the id '{widget_id}', which is a built-in variable. Validate refuses it as a reserved keyword. "
                "Give the widget another id."))
        elif widget_id in UNPARSED_IDS:
            used = re.search(rf"(?<![\w.:$]){re.escape(widget_id)}\s*\.", code_only(every_script)) is not None
            findings.append(Finding(
                "error" if used else "warning", "reserved-id", path,
                f"has the id '{widget_id}', a word the script language keeps for itself. "
                + (f"A script here names it ({widget_id}.something), and that script does not parse: Validate reports "
                   "a parsing error. " if used else "No script names it yet; the first one that does will not parse. ")
                + f"Rename the widget, for example '{widget_id}Field'."))

    # reserved-name: the same words on the other names a script can refer to. Measured with Validate on two probe
    # pages: 27 inbound endpoints read as <% word.data %>, and 27 grids whose cell reads <% word.descriptor %>.
    def names_it(word: str) -> bool:
        return re.search(rf"(?<![\w.:$]){re.escape(word)}\s*\.", code_only(every_script)) is not None

    for endpoint in page.get("endPoints", []):
        name = endpoint.get("name") if isinstance(endpoint, dict) else None
        where = f"endpoint {name}"
        if name in UNPARSED_IDS:
            used = names_it(name)
            findings.append(Finding(
                "error" if used else "warning", "reserved-name", where,
                f"is named '{name}', a word the script language keeps for itself. "
                + (f"A script here reads it ({name}.something), and that script does not parse: Validate reports a "
                   "parsing error on the script, not on the endpoint. " if used
                   else "No script reads it yet; the first one that does will not parse. ")
                + f"Rename the endpoint, for example 'get{name[:1].upper()}{name[1:]}'."))
        elif name in BUILT_IN_IDS:
            findings.append(Finding(
                "warning", "reserved-name", where,
                f"is named '{name}', which is a built-in variable. Validate only warns that the id \"has already been "
                "declared\"; a script that writes the name gets the built-in, not this endpoint. Rename the endpoint."))
        elif name in LITERAL_NAMES:
            findings.append(Finding(
                "warning", "reserved-name", where,
                f"is named '{name}'. A script that writes {name}.data parses, but it is read as the value {name}, not "
                "as this endpoint: Validate reports the endpoint as declared but never used. Rename the endpoint."))
    for path, node in widgets:
        row_name = node.get("rowVariableName")
        if row_name in BUILT_IN_IDS:
            findings.append(Finding(
                "error", "reserved-name", path,
                f"has the rowVariableName '{row_name}', which is a built-in variable. Validate refuses it as a "
                "reserved keyword. Use another name, for example 'row'."))
        elif row_name in UNPARSED_IDS:
            used = names_it(row_name)
            findings.append(Finding(
                "error" if used else "warning", "reserved-name", path,
                f"has the rowVariableName '{row_name}', a word the script language keeps for itself. "
                + (f"A cell reads it ({row_name}.something), and that script does not parse. " if used
                   else "No cell reads it yet; the first one that does will not parse. ")
                + "Use another name, for example 'row'."))

    # onload-widget: widgets are not built yet when onLoad runs.
    for script in scripts_in(page.get("onLoad")):
        touched = sorted((names_in(script) & set(by_id)) - locals_of(script))
        if touched:
            findings.append(Finding(
                "error", "onload-widget", "onLoad",
                f"touches {listed(touched)}. Widgets do not exist when onLoad runs, so the page fails with "
                f"\"Unknown Variable found: {touched[0]}\". Put the result in pageVariables here and read it from the "
                f"widget's own value."))

    is_view = str(page.get("presentation", {}).get("pageType", "")).lower() == "view"

    for index, (path, node) in enumerate(widgets):
        own_id = node.get("id")

        # view-widget-read: one deployed view page, 6 December 2026. An externalLink whose url read qp.value, where qp
        # was a text widget declared ABOVE it, passed Validate and the build; on the tenant the page showed "1 Error"
        # and Debug Logs had "Unknown Variable found: qp.value". The same page without that one property loaded. The
        # documentation has the rule in one line under the render attribute: "On view pages, a tag can't reference
        # other tags". A second view page the same day, a text whose value read qp.label, failed the same way with
        # "Unknown Variable found: qp.label" (the page stops at the first such widget, so reads of visible and of a
        # widget further down on that page were not reached). On a view page this rule replaces forward-reference, so
        # a widget is reported once.
        if is_view:
            for key, value in node.items():
                for script in scripts_in(value):
                    others = {name for name in names_in(script) & set(order) if name != own_id}
                    read_here = sorted(others - locals_of(script) - row_names - endpoint_names)
                    if read_here:
                        findings.append(Finding(
                            "error", "view-widget-read", path,
                            f"'{key}' reads {listed(read_here)}. This is a view page, and on a view page a widget "
                            f"cannot read another widget: the page fails to open with \"Unknown Variable found: "
                            f"{read_here[0]}\" although Validate reports nothing. Read what that widget reads "
                            f"instead: the endpoint data, queryParams or pageVariables."))

        # forward-reference: a load-time property that reads a widget declared later.
        for key in () if is_view else LOAD_TIME:
            for script in scripts_in(node.get(key)):
                later = {name for name in names_in(script) & set(order) if order[name] > index and name != own_id}
                ahead = sorted(later - locals_of(script) - row_names)
                if ahead:
                    findings.append(Finding(
                        "error", "forward-reference", path,
                        f"'{key}' reads {listed(ahead)}, declared further down the page. That does not exist yet "
                        f"when this widget is built, and the page fails to open. Work the value out from endpoint "
                        f"data or pageVariables, and keep it current with setValue() from the other widget's onChange."))

        # unknown-widget: a method call or property set on an id that is nowhere on the page.
        for key in EVENTS:
            for script in scripts_in(node.get(key)):
                code = code_only(script)
                known = set(by_id) | endpoint_names | locals_of(script) | row_names | set(functions) | {
                    "self", "pageVariables", "flowVariables", "queryParams", "site", "session", "this"}
                targets = {m.group(1) for m in METHOD.finditer(code)} | {m.group(1) for m in ASSIGN.finditer(code)}
                for name in sorted(targets - known):
                    findings.append(Finding(
                        "error", "unknown-widget", f"{path} {key}",
                        f"uses '{name}', which is not a widget id on this page. The script stops with a Page Error "
                        f"and none of its other lines take effect, including the ones before this one."))

                # ticked-over-hidden: onChange does not run on load, so the two start out of step.
                starts_ticked = node.get("type") == "checkBox" and (
                    node.get("value") is True or re.fullmatch(r"\s*<%\s*true\s*%>\s*", str(node.get("value", ""))))
                if key == "onChange" and starts_ticked:
                    for shown in sorted({m for m in SHOWN.findall(code) if by_id.get(m, {}).get("visible") is False}):
                        findings.append(Finding(
                            "warning", "ticked-over-hidden", path,
                            f"starts ticked, but '{shown}' starts hidden and onChange does not run on load. The first "
                            f"click unticks the box and hides what was already hidden. Start the box at false."))

        # uploader-value: seen in Debug Logs as "Exception thrown while processing 'onFileAdd' event ... Property Error
        # found: value". Only onFileAdd was deployed and read; other uploader events are not judged here.
        if node.get("type") == "fileUploader" and any(SELF_VALUE.search(code_only(s)) for s in scripts_in(node.get("onFileAdd"))):
            findings.append(Finding(
                "error", "uploader-value", f"{path} onFileAdd",
                "reads self.value. A fileUploader has no value property, so the script stops with \"Property Error "
                "found: value\", the widget shows \"A failure occurred while processing your request\" and that error "
                "blocks the page's submit until a reload. The event itself runs. Workday's events reference gives "
                "event.row (for example event.row.fileName) as the way to read the added file; that was not deployed here."))

        # row-event: two deployed edit pages, 6 December 2026. Debug Logs: "Exception thrown while processing
        # 'onRowSelect' event in tag of type 'grid' ... Unknown Variable found: event", and the same for 'onRowAdd', where
        # the row was then not added. onRowRemove was not deployed with event in it, so it is not judged.
        if node.get("type") == "grid":
            for key in NO_EVENT_OBJECT:
                if any("event" in names_in(script) - locals_of(script) for script in scripts_in(node.get(key))):
                    after = ("the row is not added" if key == "onRowAdd" else "the tick stays but nothing else in the script happens")
                    findings.append(Finding(
                        "error", "row-event", f"{path} {key}",
                        f"reads event. A grid's {key} has no event object, so the script stops with \"Unknown Variable "
                        f"found: event\", the page shows a Page Error and {after}. Read the grid instead: "
                        f"{'<grid>.rows[0] is the new row' if key == 'onRowAdd' else '<grid>.selectedRows holds the ticked rows'}."))

        if node.get("type") == "column" and node.get("sortableAndFilterable") is True:
            cell = node.get("cellTemplate") or {}
            if cell.get("type") in WRAPPERS:
                findings.append(Finding(
                    "warning", "dead-sort", path,
                    f"is sortable, but its cell is a {cell['type']}. The header gets no sort or filter menu and the "
                    f"build does not warn. Make the visible widget the cellTemplate itself and move hidden fields to "
                    f"a column that is not sortable."))

        if node.get("type") == "button":
            if "onClick" in node:
                findings.append(Finding(
                    "warning", "button-script", path,
                    "has onClick, which the build reports as an invalid property on a button. Use a widget with "
                    "onChange for a script, or point the button at a task."))
            if not (node.get("taskReference") or node.get("workdayTaskReference")):
                findings.append(Finding(
                    "error", "button-script", path,
                    "has no taskReference or workdayTaskReference. The build stops with \"You must specify either a "
                    "taskReference or workdayTaskReference attribute for the button\"."))

        # click-script: Validate, 5 December 2026, one probe page with onClick on each widget type.
        if node.get("type") in NO_CLICK and "onClick" in node:
            findings.append(Finding(
                "warning", "click-script", path,
                f"is a {node['type']} with onClick, which Validate reports as an invalid property, so the script never "
                "runs. Validate accepts onClick on a pageActionButton; onChange on an input widget also runs a script."))

        # dead-event: an event name the widget type does not have. Validate calls it an invalid property.
        if node.get("type") in NO_CLICK:
            dead = [key for key in DEAD_EVENTS if key in node]
            if node["type"] == "grid":
                dead += [key for key in DEAD_GRID_EVENTS if key in node]
            if node["type"] in NO_CHANGE and "onChange" in node:
                dead.append("onChange")
            if dead:
                hint = (" A grid accepts onRowAdd and onRowRemove." if node["type"] == "grid"
                        else " A fileUploader accepts onFileAdd and onFileRemove." if node["type"] == "fileUploader" else "")
                findings.append(Finding(
                    "warning", "dead-event", path,
                    f"is a {node['type']} with {', '.join(dead)}, which Validate reports as an invalid property, so the "
                    f"script never runs.{hint}"))

        if node.get("type") == "instanceList" and "selectedValues" in node and "selectedValuesAndDescriptors" not in node:
            empty = any(re.fullmatch(r"\s*\[\s*\]\s*", script) for script in scripts_in(node.get("values"))) or node.get("values") == []
            if empty:
                findings.append(Finding(
                    "warning", "hidden-selection", path,
                    "has selectedValues but an empty values list. A selected id is only shown when it is also in "
                    "values, so the saved value will not appear. Use selectedValuesAndDescriptors with id and "
                    "descriptor, or fill values first."))

    # cell-path: same day, same tenant. g.selectedRows[0].childrenMap.idCol.childrenMap.cId.value on a column whose cell
    # is a plain text stopped with "Property Error found: childrenMap"; childrenMap.idCol.value returned the cell, and the
    # two level path returned a hidden value when the cell was a fieldSet. Only a column this page declares is judged.
    cell_types = {node["columnId"]: (node.get("cellTemplate") or {}).get("type")
                  for _, node in widgets if node.get("type") == "column" and node.get("columnId")}
    for column in sorted({m for script in all_scripts(page) for m in CELL_OF_CELL.findall(code_only(script))}):
        if column in cell_types and cell_types[column] not in WRAPPERS:
            findings.append(Finding(
                "error", "cell-path", f"column {column}",
                f"a script reads childrenMap.{column}.childrenMap, but the cell of '{column}' is a "
                f"{cell_types[column] or 'widget'}, not a fieldSet. The script stops with \"Property Error found: "
                f"childrenMap\". The cell itself is childrenMap.{column}, so its value is childrenMap.{column}.value; "
                f"the second childrenMap exists only when the cellTemplate is a fieldSet."))

    findings.extend(method_findings(all_scripts(page)))

    if amd is not None:
        provided ={p.get("key") for p in amd.get("dataProviders", []) if isinstance(p, dict)}
        for endpoint in endpoints:
            base = endpoint.get("baseUrlType")
            if isinstance(base, str) and "<%" not in base and base not in provided:
                findings.append(Finding(
                    "error", "unknown-provider", f"endpoint {endpoint.get('name')}",
                    f"baseUrlType '{base}' is not a key in the AMD dataProviders ({', '.join(sorted(p for p in provided if p))}). "
                    f"The build stops until it is added."))
    return findings


def main(argv: list[str]) -> int:
    amd = None
    if "--amd" in argv:
        at = argv.index("--amd")
        amd = read(argv[at + 1])
        argv = argv[:at] + argv[at + 2:]
    if not argv:
        print(__doc__)
        return 2
    errors = total = 0
    for name in argv:
        if name.endswith(".script"):
            findings = lint_module(Path(name).read_text(encoding="utf-8"))
        else:
            findings = lint(read(name), amd)
        for finding in findings:
            print(finding.line(Path(name).name))
        total += len(findings)
        errors += sum(1 for finding in findings if finding.severity == "error")
    print(f"{len(argv)} page(s), {total} finding(s), {errors} error(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
