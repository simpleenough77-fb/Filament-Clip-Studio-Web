#!/bin/bash
# Read one public page in the owner's own Chrome on macOS and save what it says (read-only; one page at a time).
# For the catalog crawl in tools/BROWSER_REFRESH.md when the Claude in Chrome tools are not available but a shell on the
# owner's Mac is (for example Desktop Commander). Needs Chrome > View > Developer > "Allow JavaScript from Apple Events".
#
#   tools/chrome_read_macos.sh URL OUTFILE [WAIT_SECONDS] [JS_EXPRESSION]
#
# Opens the page in its own Chrome window, waits, evaluates the JavaScript expression (default: the page title and text),
# writes the result to OUTFILE, and closes the window. Keep to a human pace (a pause of several seconds between pages) and
# never use it to click, sign in, buy or get around a bot check.
URL="$1"; OUT="$2"; WAIT="${3:-10}"; JS="${4:-document.title + '\n' + document.body.innerText.slice(0,20000)}"
case "$URL" in https://*) ;; *) echo "https only" >&2; exit 2;; esac
/usr/bin/osascript - "$URL" "$WAIT" "$JS" > "$OUT" 2>"$OUT.err" <<'APPLESCRIPT'
on run argv
  set theURL to item 1 of argv
  set waitSecs to (item 2 of argv) as number
  set theJS to item 3 of argv
  tell application "Google Chrome"
    set w to make new window
    set URL of active tab of w to theURL
    delay waitSecs
    try
      set r to execute active tab of w javascript theJS
    on error e
      set r to "JSERROR: " & e
    end try
    close w
    return r
  end tell
end run
APPLESCRIPT
echo done >> "$OUT.err"
