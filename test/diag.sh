set -x
cd "$W"; mkdir -p shots; sw_vers; system_profiler SPDisplaysDataType | head -30
shot() { screencapture -x "shots/$1.png"; sips -s format jpeg -s formatOptions 60 --resampleWidth 1000 "shots/$1.png" --out "shots/$1.jpg" >/dev/null; { set +x; } 2>/dev/null; echo "IMG $1 $(base64 -i "shots/$1.jpg" | tr -d "\n")"; set -x; }
(cd test/d; python3 -m http.server 8123 >/dev/null 2>&1 &)
sleep 2
open -a Safari http://127.0.0.1:8123/plain.html; sleep 25; shot aplain
for n in anim invite invite0; do open -a Safari http://127.0.0.1:8123/$n.html; sleep 8; shot b$n; done
open -a Safari https://www.apple.com/; sleep 12; shot capple
unzip -q CraftLink-Join-Mac.zip -d /Applications; open "/Applications/CraftLink Join.app"; sleep 12; shot d1; sleep 30; shot d2
osascript -e 'tell application "System Events" to tell process "CraftLink-Join" to set size of window 1 to {620, 600}'; sleep 3; shot d3
log show --last 3m --style compact --predicate 'process CONTAINS "WebKit" AND (messageType == error OR messageType == fault)' 2>/dev/null | cut -c1-260 | sort -k5 | uniq -c -f4 | tail -40
ls ~/Library/Logs/DiagnosticReports /Library/Logs/DiagnosticReports
true
