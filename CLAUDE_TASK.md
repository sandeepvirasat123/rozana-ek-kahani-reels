# Daily story task (Claude scheduled task, ~03:30 IST)
1. Clone `sandeepvirasat123/rozana-ek-kahani-reels`; `sh setup.sh`.
2. Read `STORY_FORMAT.md` and the titles + `true_story` flags in `stories/*/part1.json` and `queue/*/part1.json`. Next type = opposite of the most recent story (realistic ↔ true). True topics: `tools/true_topics.txt` (unused ones first); research with web search and use only verified facts; save sources in `facts.txt`.
3. Follow the **Reach rules** in STORY_FORMAT.md (hook-first opening line, `hook` field, 35–45 s parts). Write `queue/<NEXT-DATE>/part1..4.json` (including `cast` and a scene `ai` description for the 3D picture style) + `captions.json` (`{"title","true_story","captions":[4],"hashtags"}`) for the next day that has no story yet (IST date).
4. Run `python3 tools/validate.py` on the parts, `python3 engine/preview.py` on each and look at the sheets; fix overlaps (people hidden behind props/text, note cards over faces).
5. Optionally render part 1 to check. Commit and push `queue/` only. Do not render or post anything else: GitHub Actions does that.
