# Camera (cinematography)

Write camera.json: where the viewer looks, beat by beat.

`{"keys":[{"beat":"c1-hook","frac":0,"region":"pile","shot":"medium","move":1.3,"maxZoom":1.0}, {"beat":"...","x":2700,"y":560,"z":0.9}]}`

## Rules
- Shots: close (one detail), medium (one region), wide (several regions, recaps). Move only at idea boundaries; hold still while something is being drawn.
- Moves 1.2 to 1.8 s, eased. Never move during the key word of a beat.
- Every chapter ends with a pull-back that shows how the new part connects to the old. The episode ends on the widest shot.
- Check every frame: the element being drawn must be fully inside the frame with margin.
