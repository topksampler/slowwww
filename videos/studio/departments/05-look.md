# Look (colour, light, type)

Write look.json: the palette as meanings, the title font, and the lighting (spotlight) plan.

`{"background":"#000","titleFont":"CaveatBrush","roles":{"ink":"#f4f4f0","quiet":"#8a8a8a","accent":"#e65ad8","good":"#7be08a","warn":"#f47c7c","note":"#8f8cf2","arrow":"#f2d64b","edge":"#6d6d6d"},"dim":0.28,
 "spotlight":[{"beat":"c2-merge","frac":0,"focus":["pairs","vocab"],"fade":0.6},{"beat":"c3-recap","focus":[]}]}`

## Rules
- At most 5 colours carry meaning; ink and quiet are neutral. Contrast at least 4.5:1 on the background.
- Lighting = dim what is not the point. Focus on the regions the current idea lives in; un-dim (focus []) for recaps.
- Titles in the title font, everything else in the hand font (Kalam). Choose fonts from those in KIT.md.
