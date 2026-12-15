use framework "Foundation"
use scripting additions
-- Select a single verified Photos item, or export its current rendition after manual cleanup.
on run argv
 if (count of argv) < 3 then error "Expected show|export UUID original-filename [empty-directory]"
 set actionName to item 1 of argv
 set photoID to item 2 of argv
 set expectedName to item 3 of argv
 if (length of photoID) is 36 then set photoID to photoID & "/L0/001"
 if actionName is "export" then
  if (count of argv) is not 4 then error "Use an existing empty destination directory"
  set targetDir to POSIX file (item 4 of argv) as alias
  set fs to current application's NSFileManager's defaultManager()
  set destinationItems to fs's contentsOfDirectoryAtPath:(item 4 of argv) |error|:(missing value)
  if destinationItems is missing value then error "Cannot check destination"
  if (destinationItems's |count|() as integer) > 0 then error "Destination must be empty"
 else if actionName is not "show" then
  error "Expected show or export"
 end if
 tell application "Photos"
  set selectedPhoto to media item id photoID
  if (filename of selectedPhoto) is not expectedName then error "Unexpected Photos item"
  if actionName is "show" then
   activate
   spotlight selectedPhoto
  else
   with timeout of 240 seconds
    export {selectedPhoto} to targetDir without using originals
   end timeout
  end if
  return filename of selectedPhoto
 end tell
end run
