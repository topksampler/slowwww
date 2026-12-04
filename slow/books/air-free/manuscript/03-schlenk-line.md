# The Schlenk line

If you walk into a synthetic inorganic lab, the Schlenk line is usually the first thing you see: a long glass rig fixed along the back of a fume hood, with a row of taps facing you and rubber tubing hanging from them. It looks complicated. It is really two tubes and a set of switches.

![A Schlenk line, simplified: each tap connects its flask to either the vacuum manifold or the gas manifold, never both.](assets/fig-line.svg)

## Two manifolds and a row of taps

The first tube, the vacuum manifold, is connected through a cold trap to a vacuum pump. The second, the gas manifold, is fed with dry nitrogen or argon from a cylinder and vents to the room through an oil bubbler. Between them sits a row of taps, each of which connects one port to either the vacuum or the gas, depending on which way it is turned. A flask attached to a port by thick-walled tubing can therefore be evacuated, filled with inert gas, or held under a gentle positive pressure of gas while you work.

The bubbler is a small but essential part. It is a vessel of mineral oil or silicone oil that the gas line exits through, so gas can escape from the line but air cannot get back in. It also tells you, at a glance, what is happening: a slow stream of bubbles means gas is flowing out of the line; no bubbles while you are filling a flask means gas is going into the flask; oil climbing back up the tube means something is pulling a vacuum on the gas side, and you need to stop and find out why.

The cold trap sits between the manifold and the pump. It is usually a glass vessel dipped in liquid nitrogen, and it catches solvent vapour and anything volatile before it reaches the pump oil. A rotary oil pump of the ordinary kind reaches something like a hundredth to a thousandth of a millibar on a clean line, which is good enough for nearly all bench work.

## Evacuate and refill

The basic move on a Schlenk line is the evacuate and refill cycle, often called a purge cycle. You open the flask to vacuum, pump the air out, close the tap, then turn it to the gas side and let inert gas flow in. Then you do it again, usually three times in total.

Why three? Suppose you pump the flask down to 0.1 millibar and refill to 1,000 millibar, about atmospheric pressure. Each cycle leaves behind the fraction of air that was still in the flask at the bottom of the pump-down, which is 0.1 divided by 1,000, or one part in ten thousand. Three cycles leave one part in 10<sup>12</sup>. The figure shows what that means for oxygen.

![Oxygen left in the flask after each evacuate and refill cycle, for two qualities of vacuum, against the oxygen that comes in with the inert gas itself.](assets/fig-cycles.svg)

The striking thing is how quickly the arithmetic stops mattering. After two cycles, even with a poor vacuum, the oxygen left over from the original air is below the oxygen that arrives as an impurity in the inert gas. High-purity cylinders are sold by the "number of nines", and gas sold as 99.999 percent pure may still contain a few parts per million of oxygen and water. Past that point, more cycles only add more gas with the same impurities.

So the real limits on a Schlenk line are not the number of cycles. They are leaks, at joints and taps and through old tubing; the purity of the gas and of the tubing it travels through; and, most of all, water stuck to the glass. Glass holds a film of adsorbed water that pumping at room temperature removes only slowly. That is why glassware for sensitive work is dried in an oven, assembled hot, and often heated with a heat gun while under vacuum before the first refill.

## Nitrogen or argon

Both are used, and the choice is partly money and partly chemistry. Nitrogen is cheaper and good enough for most purposes. Argon costs more but has two advantages. It is denser than air, so a flask that is briefly opened under a flow of argon keeps a blanket of it over its contents, whereas nitrogen is a little lighter than air and mixes away more readily. And argon is truly inert, while nitrogen is not quite: lithium metal reacts with nitrogen even at room temperature to form lithium nitride, and some low-valent metal complexes bind N<sub>2</sub> as a ligand. If your chemistry involves either, argon is not a luxury.

## Pressure, not suction

One habit underlies almost everything else on the line. Whenever a sensitive substance is exposed, even for a moment, gas should be flowing out of the vessel, not air flowing in. A flask is opened against a counterflow of inert gas. A septum is pierced while the flask is under slight positive pressure. When in doubt, look at the bubbler: if it is bubbling, gas is leaving the line, and air is not getting in the same way.
