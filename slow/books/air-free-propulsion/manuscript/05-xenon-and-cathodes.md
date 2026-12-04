# Ppm in the xenon

An electric thruster seems a long way from air-free chemistry. Its propellant is a noble gas, and nothing in a Hall thruster's discharge channel cares much whether there is a trace of oxygen in the feed. But there is one component that cares a great deal, and it sits at the heart of almost every Hall and gridded ion thruster: the hollow cathode.

## The emitter is the sensitive compound

A hollow cathode supplies the electrons that ionise the propellant and neutralise the beam. Inside it is a thermionic emitter, an insert heated to around a thousand degrees Celsius or more so that electrons boil off its surface. The two common emitter materials behave very differently in the presence of oxygen and water.

- **Barium oxide dispenser cathodes.** A porous tungsten matrix impregnated with a barium calcium aluminate. At operating temperature, barium and barium oxide migrate to the surface and form a layer with a low work function, around 2 electron volts. That surface layer is easily poisoned. Oxygen and water react with it and raise the work function, so the cathode needs more heat to give the same current, and repeated exposure shortens its life.
- **Lanthanum hexaboride.** LaB<sub>6</sub> has a higher work function, roughly 2.7 electron volts, and runs hotter, but it is far more tolerant of contamination. It can be exposed to air and recover, and it accepts lower purity propellant.

Goebel and Katz's *Fundamentals of Electric Propulsion*, published by JPL and free to read, discusses this trade at length. It is the closest thing the field has to Shriver and Drezdzon.

## The same habits, in a feed system

If your cathode uses a dispenser insert, the propellant and its plumbing have to meet a standard that would be familiar in an organometallic lab. Xenon for flight is bought at very high purity, with oxygen and water each in the low parts per million or below. Feed lines are cleaned, baked and purged before use. The cathode is never exposed to humid air while hot, and is often stored under dry nitrogen or vacuum between tests. Before first ignition, cathodes go through a conditioning bake-out, heated in vacuum to drive off adsorbed water and other contaminants from the insert, which is the thruster version of flame-drying glassware.

The sources of contamination are the same as on a Schlenk line too: a leak at a fitting, a regulator that has seen air, outgassing from a polymer seal, water adsorbed on the inside of a line that was assembled on a humid day. A purity spec at the bottle is only as good as the plumbing between the bottle and the insert.

## Cheaper gases

Xenon is expensive and its supply is tight, so krypton and even argon are increasingly used, notably in large commercial constellations. They ionise less easily and give lower efficiency in thrusters designed for xenon, but cost a small fraction as much. The cathode does not mind which noble gas it is fed, but it minds a great deal what comes along with it. Cheaper gases, bought in larger quantities and handled more often, make the impurity question more pressing, not less.
