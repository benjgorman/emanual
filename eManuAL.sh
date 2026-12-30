#!/bin/bash
# Copyright (c) 2026 Benjamin Gorman and eManuAL contributors
# SPDX-License-Identifier: GPL-3.0-only (additional terms: see NOTICE. AL and his artwork are licensed separately)
# Starts eManuAL from KNULLI's Tools menu. Keep it next to the eManuAL folder.
cd "$(dirname "$0")" || exit 1

# Put AL in the menu. This asks KNULLI's own menu, on this handheld, to show the pictures in images/
# for eManuAL's entry. It changes no other entry, and keeps any picture that is already set.
show_al() {
  local entry known kind field
  entry="http://127.0.0.1:1234/systems/tools/games/$(printf %s "$PWD/eManuAL.sh" | md5sum | cut -c1-32)"
  known=$(curl -sf -m 3 "$entry") || return
  for kind in thumbnail:thumb image:image marquee:marquee; do
    field=${kind%:*}
    [[ $known == *"\"$field\":"* || ! -f images/eManuAL-${kind#*:}.png ]] || curl -s -m 3 -H "Content-Type: image/png" \
      --data-binary "@images/eManuAL-${kind#*:}.png" "$entry/media/$field"
  done
}
show_al > /dev/null 2>&1 &

cd eManuAL || exit 1
# Some ways of copying to a card forget that this is a program. It reads scanned manuals.
[ -x emanual/tesseract/tesseract ] || chmod +x emanual/tesseract/tesseract
# -B stops Python saving compiled files to the card; the log goes to memory.
python3 -B -m emanual > /tmp/emanual.log 2>&1
