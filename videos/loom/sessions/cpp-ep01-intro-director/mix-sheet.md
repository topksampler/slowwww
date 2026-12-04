# Mix sheet: scene-directed

Length 1:23.72. Targets: master_lufs -16.0, true_peak_db -1.0, voice_lufs -18.5, music_under_voice 16.0, music_in_gaps 9.0, speech_band_clear 25.0, note_under_voice 16.0, pen_under_voice 34.0, room_under_voice 26.0

## Buses

- **dialogue**: hp = 80; eq = []; comp = {"thr": -18.0, "ratio": 2.2, "attack_ms": 12, "release_ms": 160}; deess = {"lo": 5000, "hi": 9000, "thr_db": -36.6, "ratio": 3, "max_db": 6}; gain_db = 3.3768
- **music**: hp = 45; lp = 9000; gain_db = 12.1013; duck_db = -4.6262; carve = {"lo": 1500, "hi": 4500}; carve_db = -8.9989
- **fx**: hp = 200; lp = 7000
- **bed**: hp = 350; lp = 4200
- **room**: size = 0.22; damping = 0.7; width = 0.9; hp = 350; lp = 5500; gain_db = -7.3564
- **hall**: size = 0.82; damping = 0.5; width = 1.0; hp = 180; lp = 7000; predelay_ms = 24; gain_db = -4.0
- **master**: fade_out = 0.8; trim_db = -0.5348; ceiling_db = -1.5

## Notes (pitched cues)

| time | what | level dB | pan | in a breath | state | path |
|---|---|---|---|---|---|---|

## Music layers

| layer | level dB | pan | room send | path |
|---|---|---|---|---|
| basses | 0.0 | +0.60 | -99.0 | clips/mx-basses |
| basses_pizz | 0.0 | +0.60 | -99.0 | clips/mx-basses_pizz |
| harp | 1.0 | -0.70 | -99.0 | clips/mx-harp |
| violins1 | 0.0 | -0.55 | -99.0 | clips/mx-violins1 |
| violins2 | 0.0 | -0.25 | -99.0 | clips/mx-violins2 |
| violas | 0.0 | +0.20 | -99.0 | clips/mx-violas |
| cellos | 0.0 | +0.45 | -99.0 | clips/mx-cellos |
| solo_cello | 3.0 | +0.15 | -99.0 | clips/mx-theme_solo_cello |
| piano | 1.0 | -0.40 | -99.0 | clips/mx-theme_piano |
| horn | -3.0 | -0.35 | -99.0 | clips/mx-theme_horn |
| solo_violin | 3.0 | -0.15 | -99.0 | clips/mx-theme_solo_violin |
| cellos_pizz | 0.0 | +0.45 | -99.0 | clips/mx-cellos_pizz |
| violas_pizz | 0.0 | +0.20 | -99.0 | clips/mx-violas_pizz |
| violins2_pizz | 0.0 | -0.25 | -99.0 | clips/mx-violins2_pizz |
| violins1_pizz | 0.0 | -0.55 | -99.0 | clips/mx-violins1_pizz |
| piano | 1.0 | -0.40 | -99.0 | clips/mx-piano |
| timpani | -2.0 | +0.00 | -99.0 | clips/mx-timpani |
| bass_drum | -2.0 | +0.10 | -99.0 | clips/mx-bass_drum |
| timpani | -2.0 | +0.00 | -99.0 | clips/mx-timpani_roll |

## Voice takes

| time | beat | level dB | path |
|---|---|---|---|
| 0:00.60 | i-cold-open | -3.8 | clips/vo-00 |
| 0:21.90 | i-cold-open-unique | -3.6 | clips/vo-01 |
| 0:40.34 | i-name-it | -0.9 | clips/vo-02 |
| 0:52.60 | i-promise | -5.1 | clips/vo-03 |
| 1:04.64 | i-map | -5.2 | clips/vo-04 |

## Pen strokes: 0 clips, 0 thinned out (each is clips/pn-NNNN, listed in session.json)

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
- **orch_seat** owns clips/mx-*/gain_db, clips/mx-*/pan, clips/mx-*/send_db, clips/mx-*/hall_db, clips/mx-*/hp, clips/mx-*/lp, buses/hall/*. Seats the orchestra: every desk at its place on the stage, left to right and front to back. The further back a desk sits, the more hall it gets and the softer its top. The composer wrote the dynamics; this agent never levels a desk against another.
- **music_even** owns lanes/music.even. An orchestra goes from one cello to forty players. Under a speaking voice that range is too wide: the quiet parts vanish and the full parts bury the words. This agent narrows the slow swing of the whole orchestra to about a third, the way a conductor holds a band down for a singer. Accents and swells inside a phrase are left alone.
- **music_form** owns lanes/music.form. Shapes the music over the episode: full where the story moves, pulled back under code reading, out where a line needs silence. Fades in and out at the ends.
- **music_level** owns buses/music/gain_db, buses/music/hp, buses/music/lp. Sets how loud the music is when nobody is talking: present in the pauses, a fixed distance under the voice.
- **duck** owns lanes/music.duck, buses/music/duck_db. Moves the music out of the way of the voice. It knows every word in advance, so it starts down before the first word and comes back only in real pauses. No pumping.
- **carve** owns lanes/music.carve, buses/music/carve, buses/music/carve_db. Clears the band where consonants live (1.5 to 4.5 kHz) in the music, only while the voice talks. The music keeps its body; the words get the space.
- **music_peaks** owns lanes/music.peaks. The composer lands accents on spoken words on purpose. This agent lets each accent speak but never over the word: where the music rises too close to the voice while it talks, it dips the music for that moment only, by exactly what is needed.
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