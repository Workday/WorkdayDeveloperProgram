# Extend page lint

## What it is

A small Python script that reads Workday Extend page files (`.pmd`) and reports mistakes that build cleanly and then fail, or quietly do nothing, once the page is open in the tenant. It is for anyone writing PMD by hand or reviewing it before a deploy.

Each of the twenty rules comes from a failure that was reproduced on a development tenant: a page was deployed, the failure was seen, and the message in App Builder > App Logs > Debug Logs was read. Most of them started as questions on the Developer Forum. The script does not replace the App Builder validator; it looks for the things the validator lets through.

It only reads files. It does not call a tenant and it does not change anything.

## What's inside

- `pmd_lint.py` is the script. Standard library only, Python 3.10 or later.
- `samples/failing.pmd` and `samples/failing.amd` are one edit page that trips every rule an edit page can.
- `samples/fixed.pmd` and `samples/fixed.amd` are the same page with each mistake corrected. The script reports nothing for it.
- `samples/failing-view.pmd` and `samples/fixed-view.pmd` are a view page for the one rule that only applies to view pages. Both use `samples/fixed.amd`.
- `sample-output.md` is the real output for all four.

## How to use it

Check one or more pages:

```
python pmd_lint.py presentation/myPage.pmd presentation/otherPage.pmd
```

Also check that every endpoint's `baseUrlType` is declared in the app metadata:

```
python pmd_lint.py presentation/*.pmd --amd presentation/myApp_abc123.amd
```

The exit code is 1 when at least one finding is an error, so it can stop a pipeline before a deploy. Warnings do not change the exit code.

What it looks for:

| Rule | Severity | What happens in the tenant |
| --- | --- | --- |
| `hidden-dependency` | error | An endpoint `url` calls a page-script function, and only the function's body reads another endpoint. The page orders calls from what the `url` expression itself names, so the url is built too early and the page fails with `Unknown Variable found: <endpoint>`. Pass the value into the function instead. |
| `onload-widget` | error | The page `onLoad` script touches a widget. Widgets do not exist yet when `onLoad` runs, and the page fails. Set a page variable there and read it from the widget's `value`. |
| `view-widget-read` | error | On a view page, a widget's property reads another widget, for example a link whose `url` is built from `statusShown.value`. On a view page a tag cannot reference other tags: the page fails to open with "Unknown Variable found: statusShown.value", wherever the other widget is declared. Read what that widget reads instead: the endpoint data, `queryParams` or `pageVariables`. On a view page this rule is reported in place of `forward-reference`. |
| `forward-reference` | error | A widget's `value` (or another load-time property) reads a widget declared further down the page. The page fails to open. |
| `unknown-widget` | error | An event script calls a method on an id that is not on the page. The script stops with a Page Error and none of its lines take effect, including the ones before the bad one. |
| `reserved-id` | error or warning | A widget whose `id` is a word the script language keeps for itself: `lt` `gt` `le` `ge` `eq` `ne` `and` `or` `not` `empty` `div` `mod` `var` `function` `return` `if` `new`, or the built-in variables `self` and `site`. A script that names the widget (`not.setValue(1)`) does not parse. An error when a script on the page names it, a warning while none does. |
| `reserved-name` | error or warning | The same words as the `name` of an inbound endpoint or the `rowVariableName` of a grid. A script that reads the name (`ne.data`, `le.descriptor`) does not parse, and Validate points at that script, not at the name. An endpoint named `self` or `site` only gets a warning that the id "has already been declared"; a row variable with those names is refused. An endpoint named `true` or `null` validates, and Validate then reports it as "declared but never used" although a widget reads `true.data`: the word is read as the value. |
| `click-script` | warning | `onClick` on an input widget (`text`, `textArea`, `number`, `date`, `checkBox`, `dropdown`, `instanceList`, `richText`, `fileUploader` and the like), a `section`, a `grid`, an `image` or an `externalLink`. Validate reports it as an invalid property, so the script never runs. Validate accepts `onClick` on a `pageActionButton`. |
| `dead-event` | warning | An event name the widget type does not have: `onEnter`, `onBlur`, `onFocus`, `onLoad`, `onSelect` or `onKeyUp` on an input widget; `onRowAdded`, `onRowRemoved`, `onRowSelected` or `onSort` on a `grid` (the names it has are `onRowAdd` and `onRowRemove`); `onChange` on an `image`, `externalLink` or grid `column`. Validate reports an invalid property, which is only a warning, so the page builds and the script never runs. |
| `endpoint-body` | warning | An inbound endpoint that carries `body`, `data`, `payload`, `requestBody`, `bodyExpression` or `parameters`. Each is an invalid property there and nothing is sent from it. Workday's events reference gives the body of a POST inbound endpoint with `onSend`, a script that returns the map to send. |
| `invoke-not-deferred` | error | A script calls `invoke()` on an inbound endpoint that does not have `"deferred": true`. Only a deferred endpoint has `invoke()`; the script stops with "Unknown Function call: .invoke()", and a call the same script made before that line has already been sent, so the user sees an error for something that was saved. To load the same data again from a script, add a second endpoint with the same url and `deferred` true. |
| `deferred-data` | error | A script calls `invoke()` on a deferred endpoint and then reads that endpoint's `data`. The call leaves no `data` property on it; the script stops with "Property Error found: data". The response is the value `invoke()` returns: `var result = reloadComments.invoke(); grid.setRows(result.data);`. |
| `uploader-value` | error | A `fileUploader` whose `onFileAdd` script reads `self.value`. The uploader has no such property: the script stops with "Property Error found: value", the widget shows "A failure occurred while processing your request", and that error blocks the page's submit until a reload. |
| `button-script` | error or warning | A `button` without `taskReference` or `workdayTaskReference` stops the build; `onClick` on a button is reported by the build as an invalid property. |
| `unknown-provider` | error | An endpoint `baseUrlType` is not a key in the AMD `dataProviders`. Checked only with `--amd`. |
| `dead-sort` | warning | A column with `sortableAndFilterable` whose `cellTemplate` is a `section` or `fieldSet`. The header gets no sort or filter menu, and the build does not warn. |
| `hidden-selection` | warning | An `instanceList` with `selectedValues` and an empty `values` list. A selected id is only shown when it is also in `values`; `selectedValuesAndDescriptors` does not need it. |
| `dropped-query` | warning | An outbound endpoint with `httpMethod` GET and parameters in its `url`. Everything after the question mark is dropped and the call leaves without them. Parameters listed in `values` do arrive, a POST keeps its query string, and so does an inbound endpoint, also a `deferred` one started with `invoke()`. |
| `buried-error-detail` | warning | `responseErrorDetail` inside an outbound endpoint. A failed call then shows only the generic failure text. The same block on `outboundData`, beside `outboundEndPoints`, shows the service's own message. |
| `ticked-over-hidden` | warning | A `checkBox` that starts ticked while the section its `onChange` shows starts hidden. `onChange` does not run on load, so the two start out of step. |

When a page fails in the tenant it shows only a generic error. The real message, with the script line, is in App Builder > App Logs, preset Debug Logs. The API Logs preset in the same panel lists each endpoint call with its status, which is how the call order behind `hidden-dependency` was confirmed.

## Before you deploy

- **It is a narrow check, not a parser**: scripts are read with regular expressions. It knows widget ids, endpoint names, `var` declarations, lambda parameters, function parameters and grid row variables. An unusual script style can produce a false finding or hide a real one, so read each finding before acting on it.
- **Only what was tested**: the rules cover `edit` pages, apart from `view-widget-read`, the one rule for `view` pages. `forward-reference` reports a widget read from further down the page only; it says nothing about other orderings. `unknown-widget` looks at `setVisible`, `setValue`, `setValues`, `setEnabled`, `setRequired`, `setLabel`, `setRows` and at assignments to `visible`, `enabled`, `required`, `value` and `label`.
- **Multi-line scripts**: App Builder lets a script run over several lines inside one JSON string. The script reads those files.
- **App reference id**: `samples/failing.amd` and `samples/fixed.amd` use the placeholder id `sampleApp_abc123`. The sample pages are for the script to read, not for deploying.
- **Tested how**: between 27 and 29 November 2026 the author reproduced each rule on a Workday development tenant, one small page per rule, deployed from App Builder and opened in the tenant: the hidden dependency (page failed with `Unknown Variable found: getCurrentUser.id`, and loaded once the id was passed in), `onLoad` touching a widget, a header reading two widgets below it, an event script naming a missing section, a box starting ticked over a hidden section, a sortable column with a section cell beside a direct text and a direct number cell, an `instanceList` with and without its option, a button with `onClick` and no task reference (build error), and a `workday-wql` endpoint with no data provider (build error). The script reports each of those pages as expected and reports nothing for the four real pages of the author's own app. The two outbound rules were added on 2 December 2026 from two more deployed pages: for `dropped-query` the gateway log showed the WQL service answering "no string to parse" to an outbound GET whose url carried the query, both as an expression and as a plain string, and answering about the data source once the parameter was moved to `values`; for `buried-error-detail` the same failing submit showed the generic text with the block inside the endpoint and the service's message with the block on `outboundData`. `reserved-id` was added on 2 December 2026 and is the one rule measured with App Builder's Validate and not with a deployed page: a probe page gave each of 27 words to a widget as its id and named it in a script. Validate answered with a parsing error for seventeen of them and with "reserved keyword" for `self` and `site`; `in`, `is`, `instanceof`, `true`, `null`, `this`, `matches` and `contains` were not refused and are not reported. `uploader-value` was added on 4 December 2026 from two pages deployed the day before: one whose `onFileAdd` read `self.value` and failed as described, and one whose `onFileAdd` only set a text widget, which ran. Only `onFileAdd` was deployed and read, so other uploader events are not judged. `reserved-name` was added on 5 December 2026 from two probe pages checked with App Builder's Validate, like `reserved-id`: 27 inbound endpoints each read as `word.data`, and 27 grids whose cell reads `word.descriptor`. Neither page was deployed, and outbound endpoint names were not tried. `click-script` and `endpoint-body` were added the same day, also from Validate alone: one probe page with `onClick` on each widget type and a deferred inbound POST carrying each guessed body property. A page using `pageActionButton` with `onClick` and a deferred POST passed Validate with no issues; it was not deployed. Workday's "Reference: PMD Scripting Events" page documents the same names; the rules report what Validate refused. `dead-event` came from two more Validate passes that day: one widget of each type carrying ten event names, and a grid and column carrying twelve. Accepted by Validate does not mean the event fires; the rule only reports names Validate refused. `invoke-not-deferred` and `deferred-data` were added on 5 December 2026 from a deployed page with four buttons over one business object: each message above is from App Logs (Debug Logs preset), and the `var result = ...invoke()` form is the one that redrew the grid. Validate reported nothing for either mistake. `deferred-data` only reports a script that does both things, the case that was run. `view-widget-read` was added on 6 December 2026 from three deploys of one page. As an edit page, a link read a text widget declared above it and the page loaded. As a view page with the same link, Validate said "No Validation Issues", the build passed, and the tenant showed "1 Error" with "Unknown Variable found: qp.value" in the Debug Logs. With that one link removed the view page loaded, and its other links (fed by the endpoint, by a grid's row variable, and by a relative url carrying a query parameter the endpoint reads through `queryParams`) all worked when clicked. Workday's externalLink page states the rule under the `render` attribute. Only a property that reads a widget's value was deployed; the rule reports any read of another widget on a view page, which is what the documentation says. The combined page in `samples/` was assembled from those cases for this example and was not itself deployed.
