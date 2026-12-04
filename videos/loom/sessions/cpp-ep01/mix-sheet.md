# Mix sheet: ep

Length 13:13.70. Targets: master_lufs -16.0, true_peak_db -1.0, voice_lufs -18.5, music_under_voice 17.0, music_in_gaps 11.0, speech_band_clear 25.0, note_under_voice 16.0, pen_under_voice 34.0, room_under_voice 26.0

## Buses

- **dialogue**: hp = 80; eq = []; comp = {"thr": -17.7, "ratio": 2.2, "attack_ms": 12, "release_ms": 160}; deess = {"lo": 5000, "hi": 9000, "thr_db": -36.4, "ratio": 3, "max_db": 6}; gain_db = 3.1724
- **music**: hp = 45; lp = 9000; gain_db = -2.0877; duck_db = -8.8445; carve = {"lo": 1500, "hi": 4500}; carve_db = 0
- **fx**: hp = 200; lp = 7000; gain_db = -1.1085
- **bed**: hp = 350; lp = 4200; gain_db = -19.0637
- **room**: size = 0.22; damping = 0.7; width = 0.9; hp = 350; lp = 5500; gain_db = -15.4498
- **master**: fade_out = 0.8; trim_db = -0.864; ceiling_db = -1.5

## Notes (pitched cues)

| time | what | level dB | pan | in a breath | state | path |
|---|---|---|---|---|---|---|
| 3:14.32 | recap: three bugs join under ownership idea (after the word 'own.') | -24.9 | +0.19 | yes | plays | clips/nt-00 |
| 3:58.27 | land: answer lands: three dies first (after the word 'three') | -24.9 | -0.11 | yes | plays | clips/nt-01 |
| 5:11.06 | land: answer lands: eight bytes (after the word '8.') | -24.4 | +0.00 | yes | plays | clips/nt-02 |
| 6:49.04 | land: answer lands: it does nothing (after the word 'Nothing.') | -24.3 | -0.15 | yes | plays | clips/nt-03 |
| 9:02.59 | recap: return-by-value payoff clicks (after the word 'cheap,') | -24.8 | +0.00 | yes | plays | clips/nt-04 |
| 9:32.85 | land: answer lands: compiler copies members (after the word 'copies') | -24.4 | +0.18 | yes | plays | clips/nt-05 |
| 10:22.83 | recap: recap of ownership habit (after the word 'habit') | -24.2 | +0.00 | yes | plays | clips/nt-06 |
| 11:23.56 | recap: noexcept reason clicks (after the word 'promise') | -31.3 | +0.00 | no | plays | clips/nt-07 |
| 12:15.36 | recap: fourth question recap (after the word 'owns') | -25.1 | +0.39 | yes | plays | clips/nt-08 |
| 12:59.21 | recap: all four questions settle (after the word 'four') | -24.2 | +0.00 | yes | plays | clips/nt-09 |

## Music layers

| layer | level dB | pan | room send | path |
|---|---|---|---|---|
| marimba | -8.6 | +0.45 | -9.0 | clips/mx-arp |
| bass | -13.7 | +0.00 | -18.0 | clips/mx-bass |
| pluck | -9.5 | -0.60 | -9.0 | clips/mx-stab |

## Voice takes

| time | beat | level dB | path |
|---|---|---|---|
| 0:00.00 | i-cold-open | -4.6 | clips/vo-00 |
| 0:19.66 | i-cold-open-unique | -3.7 | clips/vo-01 |
| 0:37.80 | i-name-it | -3.8 | clips/vo-02 |
| 0:48.10 | i-promise | -4.6 | clips/vo-03 |
| 0:58.92 | i-map | -3.9 | clips/vo-04 |
| 1:15.14 | c1-owner | -4.3 | clips/vo-05 |
| 1:31.75 | c1-three-bugs | -5.6 | clips/vo-06 |
| 1:45.77 | c1-leak-code | -3.8 | clips/vo-07 |
| 2:04.34 | c1-leak-run | -4.3 | clips/vo-08 |
| 2:22.97 | c1-uaf-code | -4.5 | clips/vo-09 |
| 2:35.02 | c1-uaf-run | -6.3 | clips/vo-10 |
| 2:51.86 | c1-double-free | -5.7 | clips/vo-11 |
| 3:02.33 | c1-the-question | -3.9 | clips/vo-12 |
| 3:15.34 | c2-destructor | -4.9 | clips/vo-13 |
| 3:27.50 | c2-widget-code | -4.1 | clips/vo-14 |
| 3:41.69 | c2-predict | -5.4 | clips/vo-15 |
| 3:50.02 | c2-run | -1.1 | clips/vo-16 |
| 4:08.71 | c2-frame | -4.8 | clips/vo-17 |
| 4:24.34 | c2-raii | -4.6 | clips/vo-18 |
| 4:45.24 | c3-unique-intro | -3.9 | clips/vo-19 |
| 5:01.34 | c3-sizeof-predict | -3.4 | clips/vo-20 |
| 5:10.27 | c3-sizeof-run | -4.1 | clips/vo-21 |
| 5:27.00 | c3-no-copy | -4.8 | clips/vo-22 |
| 5:44.74 | c3-read-error | -4.5 | clips/vo-23 |
| 5:59.28 | c3-move-code | -4.4 | clips/vo-24 |
| 6:12.10 | c3-move-run | -4.1 | clips/vo-25 |
| 6:29.35 | c3-who-deletes | -3.6 | clips/vo-26 |
| 6:44.21 | c4-what-move | -4.0 | clips/vo-27 |
| 6:52.75 | c4-cast-code | -5.1 | clips/vo-28 |
| 7:08.16 | c4-cast-run | -4.9 | clips/vo-29 |
| 7:24.70 | c4-steal | -5.7 | clips/vo-30 |
| 7:42.48 | c4-steal-why | -2.7 | clips/vo-31 |
| 7:58.01 | c4-copy-vs-move-code | -4.9 | clips/vo-32 |
| 8:09.50 | c4-copy-vs-move-run | -4.2 | clips/vo-33 |
| 8:30.36 | c4-moved-from | -5.0 | clips/vo-34 |
| 8:47.06 | c4-return | -5.1 | clips/vo-35 |
| 9:06.53 | c5-buffer-code | -4.3 | clips/vo-36 |
| 9:23.90 | c5-predict | -3.6 | clips/vo-37 |
| 9:29.04 | c5-run | -4.7 | clips/vo-38 |
| 9:51.14 | c5-rule-three | -3.9 | clips/vo-39 |
| 10:04.92 | c5-rule-zero | -3.6 | clips/vo-40 |
| 10:21.38 | c5-takeaway | -4.1 | clips/vo-41 |
| 10:35.81 | c6-setup | -5.2 | clips/vo-42 |
| 10:48.67 | c6-code | -4.0 | clips/vo-43 |
| 11:05.57 | c6-run | -1.0 | clips/vo-44 |
| 11:13.06 | c6-why | -4.7 | clips/vo-45 |
| 11:28.56 | c7-shared | -4.8 | clips/vo-46 |
| 11:41.98 | c7-run | -5.1 | clips/vo-47 |
| 11:58.80 | c7-default | -4.0 | clips/vo-48 |
| 12:11.33 | p-four | -1.8 | clips/vo-49 |
| 12:24.07 | p-replay | -3.2 | clips/vo-50 |
| 12:39.10 | p-checklist | -4.4 | clips/vo-51 |
| 12:53.78 | p-answer | -5.5 | clips/vo-52 |
| 13:05.16 | p-teaser | -4.4 | clips/vo-53 |

## Pen strokes: 341 clips, 22 thinned out (each is clips/pn-NNNN, listed in session.json)

## Pins (set by a person, no agent may change them)

- none

## Agents

- **word_sync** owns picture/retime. Reads what is written on screen and what is spoken. When a written phrase clearly matches a spoken phrase but appears more than a second away from it, it moves that drawing (and what was drawn with it) onto the words.
- **point** owns picture/points. When the picture has been still for a while and the voice says a word that is written on screen, underlines that word as it is spoken, the way a teacher taps the board. Only in still stretches, never over other text.
- **voice_level** owns clips/vo-*/gain_db. Brings every narration take to the same loudness, so no beat is louder or quieter than its neighbours.
- **voice_edges** owns clips/vo-*/fade_in, clips/vo-*/fade_out. Gives every take a short fade at both ends, longer when the file starts or ends on a live sample, so no take can click.
- **voice_ride** owns lanes/dialogue.ride. Rides the voice fader phrase by phrase (at most 3 dB), the way an engineer evens out a read by hand. Moves only in the pauses.
- **voice_tone** owns buses/dialogue/hp, buses/dialogue/eq. Looks at the long-term spectrum of the voice and trims only bands that stick out of its own smooth shape (boxiness, a ringing band). It never re-voices.
- **voice_dynamics** owns buses/dialogue/comp, buses/dialogue/deess. Sets a gentle compressor from the measured level spread of the voice, and a de-esser that only catches the sharpest few percent of S sounds.
- **voice_bus** owns buses/dialogue/gain_db. After tone and dynamics, sets the one voice fader so the voice sits at its target loudness. Everything else is balanced against this.
- **music_balance** owns clips/mx-*/gain_db, clips/mx-*/pan, clips/mx-*/send_db, clips/mx-*/hp, clips/mx-*/lp. Balances the music layers against each other and gives each its own place: bass in the middle, the moving parts left and right of the voice.
- **music_form** owns lanes/music.form. Shapes the music over the episode: full where the story moves, pulled back under code reading, out where a line needs silence. Fades in and out at the ends.
- **music_level** owns buses/music/gain_db, buses/music/hp, buses/music/lp. Sets how loud the music is when nobody is talking: present in the pauses, a fixed distance under the voice.
- **duck** owns lanes/music.duck, buses/music/duck_db. Moves the music out of the way of the voice. It knows every word in advance, so it starts down before the first word and comes back only in real pauses. No pumping.
- **carve** owns lanes/music.carve, buses/music/carve, buses/music/carve_db. Clears the band where consonants live (1.5 to 4.5 kHz) in the music, only while the voice talks. The music keeps its body; the words get the space.
- **pen_spot** owns clips/pn-*. Gives each stroke the picture draws its own quiet pen sound, exactly as long as the stroke. One clip per stroke, so any single one can be changed or removed.
- **pen_place** owns clips/pn-*/pan, clips/pn-*/send_db, clips/pn-*/at. Puts each pen sound where its stroke is on screen (left to right), and keeps it locked to the frame the stroke starts on.
- **pen_level** owns clips/pn-*/gain_db, clips/pn-*/mute. Keeps the pen far under the voice, a touch louder for big shapes than for small writing, and thins it out when many strokes pile up so it never turns into a wash of noise.
- **pen_bus** owns buses/bed/gain_db, buses/bed/hp, buses/bed/lp, lanes/bed.duck. Measures the pen as it actually sounds in the mix and holds its loudest moments at the set distance under the voice. Cuts everything outside the band a pen makes.
- **note_spot** owns clips/nt-*. Turns each spotted moment (an answer landing, a recap) into a short pitched figure built from the chord the music is playing at that second, so it can never sound like a wrong note.
- **note_time** owns clips/nt-*/nudge, clips/nt-*/in_gap. Slides each note into the breath right after its word, so it answers the voice instead of talking over it.
- **note_place** owns clips/nt-*/pan, clips/nt-*/send_db. Leans each note toward the side of the screen where the picture is active at that moment, and gives it the most room of anything in the mix.
- **note_level** owns clips/nt-*/gain_db, clips/nt-*/mute. Sets each note by its measured loudness, under the voice, lower still if it has to play under a word, and silences a note that follows another too closely.
- **fx_bus** owns buses/fx/hp, buses/fx/lp, buses/fx/gain_db. Guards the effects bus: nothing below 200 Hz (no woofer), nothing above 7 kHz (no hiss), and pulls the whole bus down if any effect ever gets closer to the voice than allowed.
- **space** owns buses/room/*, clips/vo-*/send_db. Owns the one room every sound shares. A trace of it on the voice glues the takes together; its return is held well under the voice so it reads as air, not as reverb.
- **master** owns buses/master/*. Last in the chain. Trims the whole mix to the delivery loudness and holds true peak under the ceiling. It does not compress: the balance is made upstream.