cd "$W"; sw_vers
unzip -q CraftLink-Mac.zip -d /Applications; unzip -q CraftLink-Join-Mac.zip -d /Applications
cat > ax.scpt <<'A'
on run argv
 tell application "System Events" to tell process (item 1 of argv)
  set frontmost to true
  set o to ""
  repeat with e in (entire contents of window 1)
   try
    set r to role of e
    if r is "AXStaticText" then set o to o & "T " & (value of e) & linefeed
    if r is "AXButton" then set o to o & "B " & (title of e) & " / " & (description of e) & " " & (item 1 of (position of e as list)) & "," & (item 2 of (position of e as list)) & linefeed
   end try
  end repeat
  return o
 end tell
end run
A
for a in "CraftLink Join:CraftLink-Join" "CraftLink:CraftLink"; do open "/Applications/${a%%:*}.app"; sleep 15; echo "== $a"; osascript ax.scpt "${a##*:}" | head -60; done
echo "== 押す"; osascript -e 'tell application "System Events" to tell process "CraftLink-Join"
set frontmost to true
repeat with e in (entire contents of window 1)
 try
  if role of e is "AXButton" and ((title of e) & (description of e)) contains "デザイン" then
   perform action "AXPress" of e
   exit repeat
  end if
 end try
end repeat
end tell'; sleep 3; osascript ax.scpt CraftLink-Join | grep -n 'デザイン\|サイバー\|ポップ\|動き'
