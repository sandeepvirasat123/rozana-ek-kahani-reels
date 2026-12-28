# Rozana Ek Kahani — daily story reels

`python3 engine/make.py stories/DATE/partN.json OUTDIR` renders one 9:16 reel (Hindi AI voices, lip-sync, music, captions).
`python3 engine/preview.py stories/DATE/partN.json sheet.jpg` draws one still per scene (fast; use it to check layouts before rendering).
Run `sh setup.sh` once per fresh workspace.

## Part file (JSON, UTF-8)
```json
{ "title": "चायवाले की बेटी", "file": "Chaiwale Ki Beti",      // file = ASCII name for the mp4
  "part": 1, "parts": 4, "true_story": false, "mood": "hopeful",
  "moral": "सपने हैसियत नहीं देखते…\nहिम्मत देखते हैं",          // LAST part only: shown + spoken on end card
  "moral_spoken": "सपने हैसियत नहीं देखते… हिम्मत देखते हैं।",
  "scenes": [ SCENE, ... ] }
```
Parts 1–3 automatically end with a "आगे क्या हुआ…? देखिए भाग N+1" card; part 1 shows the title + "भाग 1/4" (+ "सच्ची घटना पर आधारित" when true_story).

## Reach rules (from the reel analytics)
Dec 2026 numbers: 40-second parts with a hook first line keep ~85% of viewers past second 3 (was 40%), but most still leave before the middle, and reels get almost no comments or shares. Comments, shares and full watches are what make Facebook and Instagram push a reel to new people.

**Story choice: relatable + emotional + suspense**
- Ordinary Indian families and everyday problems that viewers live themselves: a father's sacrifice, a mother's silent struggle, old parents and grown children, a debt or job loss, exam pressure, a daughter's dream vs. society, a rich-poor or honest-dishonest clash, a neighbour or sibling betrayal, small kindness paid back years later (karma).
- Every story needs a clear wrong or danger, a villain or obstacle, a moment where all seems lost, and a **twist** nobody expects in part 4, plus smaller twists inside every part.
- Strong emotions: injustice → anger → hope → tears of joy. No lectures.

**Every part**
1. **Hook first.** The first spoken line, under 12 words, is the most gripping moment: a shock, an insult, a threat or a secret. Never open with a place or "एक गाँव में…".
2. **New viewers must understand it.** Many people see only part 2, 3 or 4, so its first two lines carry the situation in one breath, e.g. "बेटी की फ़ीस के लिए पापा ने खेत गिरवी रखा था… और आज साहूकार दरवाज़े पर खड़ा था!"
3. **`"hook"`** (part field): 3–6 Hindi words shown big from the first frame.
4. **Suspense every 8–10 seconds:** each scene ends on a turn, a question or a new problem. Put a mid-part surprise, and add `sfx` (heartbeat, door, thunder, phone, whoosh) at twists; use `mood: tense` for those scenes.
5. **Short:** 4–5 scenes, 2–3 short lines each, 350–500 characters of speech (35–45 s). `validate.py` warns above 560.
6. Parts 1–3 end on the sharpest cliffhanger, as a question. Part 4 ends with the twist and a moral line that people want to share.
7. **`"ask"`** (part field): a short question that makes people comment, shown on the end card with "कमेंट में बताइए", e.g. `"आप होते तो क्या करते?"`, `"क्या पापा ने सही किया?"`, `"आपकी माँ ने भी ऐसा किया?"`.
8. The end card asks people to follow on Facebook and Instagram. Never say when the next part comes.

**Pictures (`ai`)**: show the emotion. Name the shot (close-up of a face for strong feelings, medium shot for two people talking, wide shot only to set the place), the expression (tears in eyes, shocked open mouth, angry frown, proud smile) and the light that fits the mood (harsh noon, dim night tube light, warm diya light, rain at night). Use everyday Indian homes, shops and streets that viewers recognise. Describe only what is visible: the picture model cannot draw something missing (write "a bare wall with an empty bicycle stand", not "the bicycle is gone").

**Captions (`captions.json`)**: line 1 = hook (under 12 words, can end with an emoji); line 2 = the comment question with 👇; line 3 = "Follow करें ❤️ रोज़ एक नई कहानी". 5–7 hashtags, e.g. #RozanaEkKahani #HindiKahani #EmotionalStory #HindiStory #Kahani #MoralStory #ReelsIndia.

## 3D picture style (used every day when Cloudflare is set up)
Add to the part file:
- `"cast": {"KISHAN": "Kishan, a 12-year-old Indian village boy with short black hair, big brown eyes, orange t-shirt and khaki shorts", ...}`
  English look descriptions, identical in all 4 parts (same keys, same words). Keys in CAPITALS. Max 6 people. Older/younger versions of a person get their own key.
- every scene: `"ai": "English description of the picture using {KEY} for people"`: who is where, what they do and feel, the place, the time of day and light.
  Example: `"morning at a swollen muddy river, the wooden bridge has been washed away, {MUNNI} crying and {KISHAN} pointing at the river"`.
  Say "exactly two children" etc. when it matters; only listed characters should appear. Keep it family friendly; everyone fully clothed.
The drawn-style fields (bg, chars, props…) stay as a fallback if a picture can't be made. In this style titles/notes sit in the lower part automatically; the picture has the faces in the middle.

## SCENE
| key | values |
|---|---|
| bg | outdoor: `village` `town` `street` `field` `terrace` `river` `bridge` `school` `station` `hill` `hillwork` (half-cut) `hillcut` (road through hill) · indoor: `room` `kitchen` `classroom` `hospital` `office` · special: `note` `stage` `bokeh` |
| time | `day` `morning` `sunset` `night` (indoor: shows in the window) |
| cam | `in` (default) `out` `left` `right` `still` `shake` `sway`; `focus: [x,y]` (frame is 1080×1920, characters usually around y 1100–1760, use focus y ≈ 1250–1450) |
| fx | list: `clouds` `birds` `kites` `stars` `sparkles` (behind people) · `rain` `fireflies` `motes` `confetti` `leaves` (in front) |
| mood | overrides part mood for music: `happy` `hopeful` `sad` `tense` `emotional` |
| sfx | `[{"type":"knock|snap|whoosh|bell|thunder|cheer|horn|heartbeat|door|phone","at":seconds}]` |
| lights | warm glows `[[x,y,radius]]` (lanterns, street lamp ≈ `[lampx+95, 1080, 320]`) |
| chars | list of characters (see below). Index in this list = `who` |
| props | list of props (see below) |
| lines | narration/dialogue in order (see below) |
| min | minimum seconds for the scene |

Ground line (feet) is automatic per background (street/village ≈ 1760, indoor 1720, bridge 1290, stage 1500).

### Character
`{"kind":"girl|boy|woman|man|oldman|oldwoman","x":540,"pose":"stand|wave|raise|hold|point|pray|facepalm|think","expr":"happy|sad|cry|joy|surprised|angry|neutral|closed","cloth":[r,g,b],"back":false,"mustache":true,"y":optional,"h":optional}`
- Default heights: girl 520, boy 530, woman 640, man 700, oldman 680, oldwoman 630. Keep 2–4 characters per scene, x spaced ≥ 170 apart, inside 150–950.
- `cry`/`joy` draw falling tears. Speaking characters get automatic lip-sync; everyone blinks.
- Keep the same `cloth` for the same person across all parts so viewers recognise them. Show ageing by switching kind (girl→woman, man→oldman).

### Prop
`{"type":T,"x":..,"y":..,"s":60,"color":[r,g,b],"front":true}` — `front:true` draws in front of people.
Held props: `{"type":"book","on":0}` puts it in character 0's hands (`"hand":"r"` or `"l"` for one hand, e.g. a raised hammer with pose `wave`) (`dx`,`dy` to nudge).
Types: `hammer rocks kite book bag cycle lantern trophy letter phone flowers pot cot table chair plant stall sign lamp medal tiffin bat ball frame`.
`sign` accepts `text` (Hindi ok, `\n` for lines), `w`,`h` (half-size multipliers of s), `fs` font size, `tcolor`, `legs` (post height).
Typical sizes: stall s=110 (`x`≈330, a person standing behind it at `y:1720`), cycle s=120 `y:1745`, lamp s=110.

### Line
`{"text":"spoken Hindi","show":"on-screen text (\n ok, '' to hide)","who":0,"voice":"narrator|girl|boy|woman|man|man2|oldman|oldwoman","style":"sub|note","pre":0.4}`
- No `who` → narrator (female voice). With `who`, the voice follows that character's kind; use `"voice":"man2"` for a second adult male so two men sound different.
- `style:"note"` shows a paper note card (centre y 720 by default, above heads) (letters, prices, messages).
- Write numbers in words in `text` (दो हज़ार) and digits in `show` (रु. 2000). Avoid symbols like ₹ and emoji (font lacks them).
- Keep each spoken line under ~20 words; subtitles ≤ 2 lines of ~28 characters.

## Story rules
- 4 parts per story, each 40–85 s: 4–6 scenes, ending on a cliffhanger (parts 1–3); part 4 resolves with a clear moral.
- Alternate days: realistic everyday-life stories (family, village, school, work, struggle, kindness) and true stories of real people.
- True stories: research with web search first; keep names, places, dates and events accurate; set `"true_story": true`; don't put invented quotes in a real person's mouth (narrate instead, or use well-documented quotes); avoid politics, religion-conflict, violence, tragedy involving children.
- Suitable for all ages. No ghosts or fantasy on realistic days.
- Check `stories/` so a story is never repeated.
- Also write `stories/DATE/captions.md`: story type, one Instagram caption per part (Hindi, 1–2 lines, emoji ok there) and one hashtag line.
- Indoor `rain` shows only through the window (room/kitchen/office).
