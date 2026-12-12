# Sample output

Produced by the script in this folder.

## `python pmd_lint.py samples/failing.pmd --amd samples/failing.amd`

```
error   script-value        failing.pmd: page script, pageLimit: the script block declares 'pageLimit' with a value that is not a function. The page fails on load with a Page Error and no line in the Debug Logs, and Validate does not report it. A script block holds function declarations only: write var pageLimit = function() { return ...; }; and call pageLimit().
error   hidden-dependency   failing.pmd: endpoint getManagers: url calls buildQuery(), which reads endpoint 'getCurrentUser' inside itself. The page orders calls from what the url expression names, so this url is built before 'getCurrentUser' has answered and the page fails with "Unknown Variable found: getCurrentUser". Pass the value in instead: buildQuery(getCurrentUser.<field>).
warning dropped-query       failing.pmd: endpoint notifyManagers: is an outbound GET with parameters in the url. An outbound GET drops everything after the question mark, so the call leaves without them. Put each parameter in values (outboundPath is the parameter name), or make it an inbound endpoint with deferred true and start it with notifyManagers.invoke().
warning buried-error-detail failing.pmd: endpoint notifyManagers: has responseErrorDetail inside the endpoint. There it is ignored and a failed call shows only "A failure occurred while processing your request". Move the block to outboundData, beside outboundEndPoints, to show the service's own message.
error   row-scope           failing.pmd: outbound endpoint notifyManagers: reads row, a grid's row or index variable. Those exist only while the grid draws its rows; at Submit the script stops with "Unknown Variable found: row", although Validate and the build pass. Keep the value in a cell and read the cell here: grid.getRows()[n].childrenMap.<columnId>.value.
error   inbound-method      failing.pmd: endpoint removeRoster: is an inbound endpoint with httpMethod DELETE. The build accepts it, and invoke() on it then stops the script with "Http method DELETE from inbound endpoint removeRoster is not supported"; nothing is sent. An inbound endpoint sends GET or POST. Send this call as an outbound endpoint, which runs when the page is submitted, or invoke a deferred POST to an orchestration that makes the call.
error   batch-uri           failing.pmd: endpoint readRows: builds a relativeUri that starts with apps/. The batch call answers 200 and the subrequest inside it fails with "No 'service' or invalid 'service' found in URL". The first part of relativeUri is the service itself; for the app's own business objects that is the app's reference ID, without apps/. Read each subrequest's status in the answer: the outer call does not fail.
warning endpoint-body       failing.pmd: endpoint addNote: has body, which Validate reports as an invalid property on an inbound endpoint, so nothing is sent from it. Workday's events reference gives the body of a POST inbound endpoint with onSend, a script that returns the map to send.
error   invoke-not-deferred failing.pmd: endpoint getManagers: a script calls getManagers.invoke(), and getManagers is not deferred. Only an endpoint with deferred true has invoke(); the script stops there with "Unknown Function call: .invoke()", and any call the same script made before that line has already been sent. To load the same data again from a script, add a second endpoint with the same url and deferred true, and read what its invoke() returns.
error   deferred-data       failing.pmd: endpoint addNote: a script calls addNote.invoke() and then reads addNote.data. The call leaves no data property on a deferred endpoint; the script stops with "Property Error found: data". The response is what invoke() returns: var result = addNote.invoke(); then result.data.
warning offset-from-address failing.pmd: endpoint getPageRows: runs on load and takes its offset from the page address (queryParams.offset). Workday's query service refuses an offset for a query until the first page of that same query has been read (500, S24, "Requests with offsets need to be run after an initial request without an offset"), so a page opened straight at a later offset shows an empty grid, or fails without bestEffort. Read the first page on load, and fetch later pages from a button with a deferred endpoint that has the same query text.
warning param-sum           failing.pmd: query parameter offset: a script adds a number to queryParams.offset. A query parameter is text, so the number is joined on the end: with offset=2 in the address, queryParams.offset + 2 gave 22. Keep the running number in a number widget and add to that.
error   reserved-id         failing.pmd: pageBody > not: has the id 'not', a word the script language keeps for itself. A script here names it (not.something), and that script does not parse: Validate reports a parsing error. Rename the widget, for example 'notField'.
error   reserved-name       failing.pmd: endpoint ne: is named 'ne', a word the script language keeps for itself. A script here reads it (ne.something), and that script does not parse: Validate reports a parsing error on the script, not on the endpoint. Rename the endpoint, for example 'getNe'.
error   onload-widget       failing.pmd: onLoad: touches widget 'total'. Widgets do not exist when onLoad runs, so the page fails with "Unknown Variable found: total". Put the result in pageVariables here and read it from the widget's own value.
error   forward-reference   failing.pmd: pageBody > total: 'value' reads widgets 'amountOne' and 'amountTwo', declared further down the page. That does not exist yet when this widget is built, and the page fails to open. Work the value out from endpoint data or pageVariables, and keep it current with setValue() from the other widget's onChange.
error   unknown-widget      failing.pmd: pageBody > showWestern onChange: uses 'westernNamesection', which is not a widget id on this page. The script stops with a Page Error and none of its other lines take effect, including the ones before this one.
warning ticked-over-hidden  failing.pmd: pageBody > showWestern: starts ticked, but 'westernNameSection' starts hidden and onChange does not run on load. The first click unticks the box and hides what was already hidden. Start the box at false.
warning hidden-selection    failing.pmd: pageBody > ledger: has selectedValues but an empty values list. A selected id is only shown when it is also in values, so the saved value will not appear. Use selectedValuesAndDescriptors with id and descriptor, or fill values first.
warning dead-sort           failing.pmd: pageBody > models > model: is sortable, but its cell is a section. The header gets no sort or filter menu and the build does not warn. Make the visible widget the cellTemplate itself and move hidden fields to a column that is not sortable.
error   row-event           failing.pmd: pageBody > picks onRowSelect: reads event. A grid's onRowSelect has no event object, so the script stops with "Unknown Variable found: event", the page shows a Page Error and the tick stays but nothing else in the script happens. Read the grid instead: <grid>.selectedRows holds the ticked rows.
error   uploader-value      failing.pmd: pageBody > receipt onFileAdd: reads self.value. A fileUploader has no value property, so the script stops with "Property Error found: value", the widget shows "A failure occurred while processing your request" and that error blocks the page's submit until a reload. The event itself runs. Workday's events reference gives event.row (for example event.row.fileName) as the way to read the added file; that was not deployed here.
warning dead-event          failing.pmd: pageBody > noteText: is a textArea with onBlur, which Validate reports as an invalid property, so the script never runs.
warning click-script        failing.pmd: pageBody > addNoteLink: is a richText with onClick, which Validate reports as an invalid property, so the script never runs. Validate accepts onClick on a pageActionButton; onChange on an input widget also runs a script.
warning button-script       failing.pmd: pageBody > refresh: has onClick, which the build reports as an invalid property on a button. Use a widget with onChange for a script, or point the button at a task.
error   button-script       failing.pmd: pageBody > refresh: has no taskReference or workdayTaskReference. The build stops with "You must specify either a taskReference or workdayTaskReference attribute for the button".
error   cell-path           failing.pmd: column pickCode: a script reads childrenMap.pickCode.childrenMap, but the cell of 'pickCode' is a text, not a fieldSet. The script stops with "Property Error found: childrenMap". The cell itself is childrenMap.pickCode, so its value is childrenMap.pickCode.value; the second childrenMap exists only when the cellTemplate is a fieldSet.
error   unknown-method      failing.pmd: method toLowerCase: a script calls .toLowerCase(), which the script language does not have. The build passes and the script stops with "Unknown Function call: .toLowerCase(...)". On the test page lowerCase() returned the lower case text.
error   unknown-provider    failing.pmd: endpoint getManagers: baseUrlType 'workday-wql' is not a key in the AMD dataProviders (workday-batch, workday-common). The build stops until it is added.
error   unknown-provider    failing.pmd: endpoint getPageRows: baseUrlType 'workday-wql' is not a key in the AMD dataProviders (workday-batch, workday-common). The build stops until it is added.
1 page(s), 30 finding(s), 19 error(s)
```

Exit code 1.

## `python pmd_lint.py samples/fixed.pmd --amd samples/fixed.amd`

```
1 page(s), 0 finding(s), 0 error(s)
```

Exit code 0.

## `python pmd_lint.py samples/failingView.pmd --amd samples/fixed.amd`

```
error   view-widget-read    failingView.pmd: recordsBody > otherStatus: 'url' reads widget 'statusShown'. This is a view page, and on a view page a widget cannot read another widget: the page fails to open with "Unknown Variable found: statusShown" although Validate reports nothing. Read what that widget reads instead: the endpoint data, queryParams or pageVariables.
1 page(s), 1 finding(s), 1 error(s)
```

Exit code 1.

## `python pmd_lint.py samples/fixedView.pmd --amd samples/fixed.amd`

```
1 page(s), 0 finding(s), 0 error(s)
```

Exit code 0.
