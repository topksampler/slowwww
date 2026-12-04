# Hydrazine on a hot bed

Hydrazine is so familiar as a propellant that it is easy to forget it is also a reactive small molecule with a chemist's list of sensitivities. It is a strong reducing agent. It reacts with oxygen, slowly at room temperature and faster on many metal surfaces. It is hygroscopic and forms a hydrate with water. It absorbs carbon dioxide from air to form carbazic acid and its salts. A bottle of hydrazine left open on a bench does not catch fire, but it is no longer the liquid that was poured into it. Everything that propulsion engineers do to keep it in specification is air-free technique by another name.

## A specification is a ppm budget

Propellant hydrazine is bought to a specification that lists not only the hydrazine content but limits on water, particulates, chloride, carbon dioxide, aniline and other carbon-containing impurities. In the United States that is the military specification MIL-PRF-26536, which defines several grades, including a high-purity grade with much tighter limits on carbon-containing impurities. Those limits are not there for the chemistry of combustion. They are there for the catalyst.

## The bed

A hydrazine monopropellant thruster has no oxidiser. Instead, liquid hydrazine is sprayed onto a bed of catalyst, and the classic catalyst is iridium on porous alumina granules, developed in the 1960s and long known by its Shell trade name, Shell 405. The iridium decomposes hydrazine at room temperature, which is the property that made the whole technology possible: no igniter, no preheat strictly required, just a valve.

Two reactions happen in the bed. The first is the decomposition of hydrazine itself, which is strongly exothermic:

3 N<sub>2</sub>H<sub>4</sub> → 4 NH<sub>3</sub> + N<sub>2</sub>

The second is the dissociation of some of that ammonia, which absorbs heat:

4 NH<sub>3</sub> → 2 N<sub>2</sub> + 6 H<sub>2</sub>

How far the second reaction goes depends on the bed: its length, its loading, the residence time of the gas. And it matters, because it changes both the temperature and the molar mass of the exhaust, the two quantities that set specific impulse.

![Mean molar mass of the exhaust as ammonia dissociates. Computed from the two reactions above; temperature, which falls at the same time, is not shown.](assets/fig-dissociation.svg)

Taken alone, a lower molar mass is good for specific impulse, since exhaust velocity goes roughly as the square root of temperature over molar mass. But the second reaction is endothermic, and the temperature falls faster than the molar mass does. The net effect is that specific impulse falls as ammonia dissociation rises, and thruster designers keep dissociation as low as their bed geometry allows. It is a neat example of a result that stoichiometry alone gets wrong.

## How beds die

Catalyst beds wear out, and the ways they do are familiar to anyone who has watched a precious metal catalyst die in a flask.

- **Poisoning and fouling.** Carbon-containing impurities, aniline above all, decompose on the iridium surface and leave deposits that block active sites. This is why high-purity hydrazine grades exist, and why a thruster that has to fire hundreds of thousands of pulses is filled with them.
- **Cold starts.** Firing onto a cold bed floods it with liquid before decomposition is fast enough to keep up, giving pressure spikes and mechanical stress on the granules. Spacecraft keep their thruster beds warm with heaters, often at a hundred degrees Celsius or more, to make starts gentle.
- **Attrition.** Granules crack and turn to fines under repeated thermal and pressure cycling. Fines pack and change the flow through the bed, and voids open up near the injector. Performance drifts and roughness grows.
- **Oxidation of the support and the metal.** Exposure to air and moisture between ground tests, especially while hot, changes the surface. Beds that are tested on the ground are purged with dry nitrogen afterwards for the same reason a catalyst in a glovebox is never left in the antechamber.

In each case the remedy is the bench remedy: purity, dryness, an inert atmosphere, and gentle thermal handling.
