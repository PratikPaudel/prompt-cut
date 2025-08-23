- [x] YCombinator Video cut down to 10 minutes
- [x] get some audio tracks in repo
- [ ] mcp for adding captions to video?

## Python Cutter

1. Take in Video
2. Extract Audio
3. Generate subtitles from audio.
4. Embed subtitles into video
5. Find the correct subsections of the video to cut
[
  [0,5],
  [10,15],
  [20,25],
]
-----------------------------------------
6. Cut these sections from the video and save them as individual clips
7. Combine the clips
8. Save the combined clip video
9. Tell front end to download combined clip video


## Scratchpad
claude -p "What is the capital of Quebec" \
  --append-system-prompt "You are a geography expert"
