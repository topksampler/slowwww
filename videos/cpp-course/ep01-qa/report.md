# Inspection: cpp-ep01-ownership-move
video: /tmp/claude-0/local/studio/episodes/cpp-ep01-ownership-move/score/ep01-clean.mp4
verdict: PASS

| check | ok | value | target | note |
|---|---|---|---|---|
| voice in sync with picture (start, middle, end) | yes | [0, 0, 0] | within 40 ms, drift under 20 ms |  |
| video length matches narration | yes | -0.0 | within 1.5 s |  |
| every drawing finds its spoken word | yes | 0 of 262 missing | all found |  |
| voice pitch moves (not monotone) | yes | median 13.8 st, 0 flat beats | p10 to p90 range of 4 semitones or more per beat |  |
| no level jumps between beats | yes | [] | under 4 dB from one beat to the next |  |
| no unexplained silences inside a beat | yes | [] | no gap over 1.2 s beyond a [pause] |  |
| spoken text: respelled letters | yes | 0 (0.0/min) | at most 1 per minute |  |
| spoken text: code read symbol by symbol | yes | 0 (0.0/min) | at most 1 every 2 minutes |  |
| spoken text: toy metaphors (box, arrow) | yes | 0 (0.0/min) | at most 1 per minute |  |
| variable a said as a letter, not "uh" | yes | [] | each variable a lasts 0.15 s or more (the article is about 0.10 s) |  |
| no words skipped by the voice | yes | 0 | no run of 3+ script words missing |  |
| named variables heard as letters | yes | 0 | at most 1 miss |  |
| speech rate | yes | 141 | 120 to 175 words per minute |  |
| residual is clean of voice (bed checks are valid) | yes | -0.21 | correlation with the voice under 0.5 | if NO, the bed and event checks are not reliable for this file |
| no crackle or clicks in music and effects | yes | 0 per minute | at most 6 per minute |  |
| music and effects not hissy (energy above 7 kHz) | yes | 0.0% | under 2% of their energy |  |
| no rumble (energy below 80 Hz) | yes | 0.8% | under 15% |  |
| music in the gaps sits under the voice | yes | -13.8 dB | at least 12 dB under the voice level |  |
| music under speech leaves room | yes | -25.0 dB | at least 20 dB under the voice |  |
| pencil texture stays low | yes | -58.6 dB | at least 30 dB under the voice |  |
| gaps are not hiss (spectral flatness) | yes | 0.0 | flatness under 0.2 (1 = white noise) |  |
| every audible sound has a reason (a cue or something on screen) | yes | 0 unexplained of 10 | at most 1 every 2 minutes |  |
| no sound louder than the voice | yes | [] | every onset under the voice level |  |
| no black stretches | yes | [] | none over 0.5 s |  |
| picture never frozen for 12 s+ | warn | ['242.167', '294.467', '385.133'] | none | warning only: look at these boards |
