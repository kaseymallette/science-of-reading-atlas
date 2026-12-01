"""Baseline: how similar is clearly unrelated text to the 10 definitions?

Cosine similarity with this model is not on a 0-to-1 "percent" scale: any two
English texts score well above 0. To give the corpus scores a floor to compare
against, this scores ten short passages on topics unrelated to reading (written
for this purpose, about the length of a median corpus passage, 167 words) against
the 10 definitions, using the same model and settings as the corpus (src/embed.py).

Output:
    data/similarity/baseline.csv   one row per unrelated text, one score per definition

Usage:
    uv run src/baseline.py
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from embed import encode, load_model  # same model and settings as the corpus

ROOT = Path(__file__).resolve().parents[1]
EMB = ROOT / "data" / "embeddings"
OUT = ROOT / "data" / "similarity"

UNRELATED = {
    "Weather": (
        "A cold front moving in from the northwest will bring a sharp drop in temperatures "
        "overnight, with lows near freezing in the valleys and a hard frost likely in rural "
        "areas. Winds will shift to the north and gust up to thirty miles per hour behind the "
        "front, making it feel colder than the thermometer suggests. Scattered showers ahead "
        "of the boundary could change briefly to wet snow at higher elevations before skies "
        "clear by morning. High pressure building in from Canada will keep conditions dry and "
        "sunny through the weekend, though afternoon highs will struggle to reach the upper "
        "forties. Farmers are advised to protect sensitive crops and bring livestock into "
        "sheltered areas tonight. A gradual warming trend is expected early next week as the "
        "high moves offshore and southerly winds return, pushing temperatures back toward "
        "seasonal averages by Wednesday. Another system may approach from the west late in the "
        "week, bringing a chance of steady rain."),
    "Cooking": (
        "Start by browning the chicken thighs skin side down in a heavy pan over medium-high "
        "heat until the skin is deeply golden and crisp, about eight minutes. Remove the "
        "chicken and pour off all but two tablespoons of the fat. Add sliced onions and a pinch "
        "of salt, and cook until soft and lightly caramelized. Stir in minced garlic, smoked "
        "paprika, and a spoonful of tomato paste, cooking for another minute until fragrant. "
        "Deglaze the pan with a splash of white wine, scraping up the browned bits from the "
        "bottom. Add crushed tomatoes, a bay leaf, and a cup of chicken stock, then nestle the "
        "chicken back into the sauce, skin side up. Transfer the pan to a hot oven and roast "
        "uncovered for twenty-five minutes, until the chicken is cooked through and the sauce "
        "has thickened. Finish with chopped parsley and a squeeze of lemon, and serve with "
        "crusty bread or rice."),
    "Baseball": (
        "The home team rallied in the bottom of the ninth inning, scoring three runs off the "
        "visiting closer to win the game four to three. Trailing by two with one out, the "
        "leadoff hitter drew a walk on a full count, and the next batter lined a double into "
        "the left field corner to put runners on second and third. After an intentional walk "
        "loaded the bases, the catcher hit a sharp ground ball up the middle that scored two "
        "runs to tie the game. The winning run came home on a sacrifice fly to deep center "
        "field. The starting pitcher had allowed only one earned run over seven innings, "
        "striking out nine, but left with no decision. The win moves the team within two games "
        "of first place with three weeks left in the regular season, and they open a "
        "four-game series against their division rival on Thursday night."),
    "Car repair": (
        "If the brakes squeal or grind when you stop, the pads may be worn down to the metal "
        "backing plate. To replace them, loosen the lug nuts, raise the car on a jack, and set "
        "it securely on jack stands before removing the wheel. Remove the two bolts holding the "
        "caliper, lift it off the rotor, and hang it with a wire so the brake hose is not "
        "stretched. Slide the old pads out of the bracket and compare their thickness with the "
        "new ones. Use a C-clamp to push the caliper piston back into its bore, making room for "
        "the thicker new pads. Check the rotor for deep grooves or warping, and have it "
        "resurfaced or replaced if needed. Install the new pads with the wear indicators "
        "positioned correctly, reattach the caliper, and torque the bolts to the "
        "manufacturer's specification. Pump the brake pedal several times before driving to "
        "seat the pads."),
    "Tax filing": (
        "Taxpayers who itemize deductions must choose between the standard deduction and the "
        "total of their eligible itemized expenses, whichever is larger. Common itemized "
        "deductions include state and local taxes up to the annual limit, mortgage interest on "
        "a primary residence, charitable contributions to qualified organizations, and medical "
        "expenses that exceed a set percentage of adjusted gross income. Keep receipts, bank "
        "statements, and acknowledgment letters for every donation, since the agency may "
        "request documentation during an audit. Self-employed filers should also track business "
        "expenses such as equipment, mileage, and a portion of home office costs, and may need "
        "to make quarterly estimated payments to avoid underpayment penalties. Filing "
        "electronically with direct deposit is the fastest way to receive a refund. If you "
        "cannot file by the deadline, you can request an automatic extension, but any tax owed "
        "is still due on the original date."),
    "Astronomy": (
        "A star like the Sun spends most of its life fusing hydrogen into helium in its core, "
        "a stage that lasts roughly ten billion years. When the core hydrogen runs out, the "
        "core contracts and heats up while the outer layers expand and cool, turning the star "
        "into a red giant many times its original size. Helium fusion eventually begins in the "
        "core, producing carbon and oxygen. Near the end of this phase, the star sheds its outer "
        "layers into space, forming a glowing shell of gas known as a planetary nebula. What "
        "remains is a white dwarf, a dense object about the size of Earth that slowly cools "
        "over billions of years. Much more massive stars follow a different path, fusing "
        "heavier elements until the core collapses in a supernova explosion that can leave "
        "behind a neutron star or a black hole."),
    "Gardening": (
        "Tomatoes grow best in full sun with at least six to eight hours of direct light each "
        "day. Before planting, work a few inches of compost into the soil and test the pH, "
        "aiming for slightly acidic conditions between six and seven. Set transplants deeper "
        "than they grew in their pots, burying part of the stem, because tomatoes form roots "
        "along any buried section and develop a stronger base. Space plants about two feet "
        "apart to allow air to circulate, which helps prevent fungal diseases such as early "
        "blight. Water deeply at the base of the plant rather than on the leaves, and keep the "
        "soil evenly moist to avoid cracked fruit and blossom end rot. A layer of straw mulch "
        "conserves moisture and keeps soil from splashing onto the lower leaves. Stake or cage "
        "indeterminate varieties early, and pinch off suckers to direct energy toward fruit. "
        "Harvest when the fruit is fully colored but still firm."),
    "Travel": (
        "The coastal road south of the city winds along cliffs above the ocean, with pullouts "
        "every few miles where travelers can stop to watch the waves crash against the rocks "
        "below. Plan to leave early in the morning, before the fog lifts and traffic builds, "
        "and allow a full day for the drive even though the distance is under two hundred "
        "miles. The small harbor town at the halfway point has a handful of seafood "
        "restaurants, a lighthouse that is open for tours on weekends, and a short trail to a "
        "beach where seals gather in the spring. Gas stations are scarce along the most remote "
        "stretch, so fill the tank before leaving town. Lodging books up months ahead during "
        "the summer, but campgrounds in the state park often have openings on weeknights. "
        "Bring layers, since temperatures can swing twenty degrees between the foggy coast and "
        "the sunny inland valleys."),
    "Music": (
        "A symphony orchestra is divided into four sections: strings, woodwinds, brass, and "
        "percussion. The strings, including violins, violas, cellos, and double basses, form "
        "the largest group and usually carry the main melodic lines. Woodwinds such as flutes, "
        "oboes, clarinets, and bassoons add color and often play solo passages. The brass "
        "section, with trumpets, horns, trombones, and tuba, provides power at climactic "
        "moments, while timpani, cymbals, and other percussion instruments mark rhythm and "
        "accent. The conductor stands in front of the ensemble, setting the tempo with the "
        "right hand and shaping dynamics and phrasing with the left. Before a concert, the "
        "principal oboist sounds a single pitch so the rest of the orchestra can tune. A "
        "typical symphony has four movements that contrast in tempo and character, often "
        "ending with a fast and energetic finale."),
    "Plumbing": (
        "A running toilet usually means water is leaking from the tank into the bowl, wasting "
        "hundreds of gallons a day. Start by removing the tank lid and checking the flapper, the "
        "rubber seal at the bottom of the tank. If it is warped, cracked, or covered in mineral "
        "buildup, it will not seal properly against the flush valve. Turn off the water supply "
        "at the valve behind the toilet, flush to empty the tank, and unhook the old flapper "
        "from the overflow tube. Take it to a hardware store to find a matching replacement, "
        "then attach the new one and adjust the chain so it has just a little slack. If the "
        "water level is too high and spills into the overflow tube, lower the float on the "
        "fill valve. Turn the water back on, let the tank refill, and listen for any hissing "
        "that would indicate a continuing leak."),
}


def main() -> None:
    subjects = (EMB / "subjects.txt").read_text().strip().split("\n")
    Q = np.load(EMB / "subjects.npy")
    model = load_model()
    names = list(UNRELATED)
    B = encode(model, [UNRELATED[n] for n in names]) @ Q.T

    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "baseline.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["unrelated_text", *subjects])
        for n, row in zip(names, B):
            w.writerow([n, *(f"{x:.4f}" for x in row)])
    print(f"Unrelated texts: min {B.min():.3f}, mean {B.mean():.3f}, max {B.max():.3f}")
    for j, s in enumerate(subjects):
        print(f"  {s}: mean {B[:, j].mean():.3f} (range {B[:, j].min():.3f}-{B[:, j].max():.3f})")


if __name__ == "__main__":
    main()
