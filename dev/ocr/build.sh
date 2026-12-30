#!/bin/bash
# Copyright (c) 2026 Benjamin Gorman and eManuAL contributors
# SPDX-License-Identifier: GPL-3.0-only (additional terms: see NOTICE. AL and his artwork are licensed separately)
# Rebuilds emanual/tesseract/ from the official sources. Needs Docker, and takes about two minutes on a
# computer with a 64-bit ARM processor. The result is already in the repository, so this is rarely needed.
set -e
cd "$(dirname "$0")"
folder=../../emanual/tesseract
docker build --platform linux/arm64 --output "type=local,dest=$folder" .
model=https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/4.1.0/eng.traineddata
curl -fL -o "$folder/eng.traineddata" "$model"
echo "7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2  $folder/eng.traineddata" | shasum -a 256 -c
