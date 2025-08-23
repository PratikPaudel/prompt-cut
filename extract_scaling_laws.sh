#!/bin/bash

# Extract scaling laws section from video

claude --print --allowedTools="Bash(ffmpeg,ffprobe,cat,grep),Read" \
  'Extract embedded subtitles from backend/uploads/ycinterviewwithtimecodes_with_subs.mp4
  to an SRT file using ffmpeg -map 0:s:0. Then read the SRT file to find
  where ${USER-QUERY} is discussed, note the start and end timecodes for that section.
  Use ${TIMECODES} as a guide for where to edit.
  Finally, use ffmpeg with -ss and -to to create backend/uploads/scaling_laws_clip.mp4
  containing just that section requested with all streams preserved.'
