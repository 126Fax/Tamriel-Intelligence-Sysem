# GA Labelled Dataset from UESP (29 November 2026)

## Source and collection

- **Dump:** `uespwiki-2026-11-29-current.xml.bz2`
- **Path:** `/workspaces/Tamriel-Intelligence-Sysem/data/raw/uespwiki-2026-11-29-current.xml.bz2`
- **Snapshot date:** 2026-11-29
- **Sample:** 5,000 content pages; 8,327 XML records read; cap 50,000
- **Run time:** 25.28 seconds
- **Selection seed:** 7
- **Maximum per label:** 16

The builder reuses the bounded sample, wiki-markup cleanup, and subject/object candidate extraction from the first-stage phrase discovery tool. It uses exact phrase rules for the provisional labels and never edits the XML, extraction pipeline, database, or GA.

**Dataset size:** 111 provisional examples (86 training and 25 test).

## Class distribution

| Label | Total | Training | Test |
| --- | ---: | ---: | ---: |
| `naming` | 16 | 14 | 2 |
| `navigation` | 4 | 3 | 1 |
| `appearance` | 16 | 12 | 4 |
| `lives_in` | 15 | 13 | 2 |
| `located_in` | 16 | 12 | 4 |
| `leadership_rule` | 16 | 11 | 5 |
| `membership` | 4 | 3 | 1 |
| `containment` | 8 | 7 | 1 |
| `province` | 0 | 0 | 0 |
| `other` | 16 | 11 | 5 |

Counts are based only on the examples selected after phrase and subject/object screening. A missing class has zero selected examples; the report does not fill a class with invented or weakly supported data.

## Labels and criteria

| Label | Meaning in this dataset |
| --- | --- |
| `naming` | An entity is named, called, or known by another name. |
| `navigation` | A door, route, or other entity leads to a destination. |
| `appearance` | An entity appears in a game or setting. |
| `lives_in` | A character or group lives in a place. |
| `located_in` | An entity is located, found, or can be found in a place. |
| `leadership_rule` | A group or territory is led or ruled by another entity. |
| `membership` | A collection or group includes a member or item. |
| `containment` | A container or structure contains another entity. |
| `province` | A place is explicitly described as a province of or in a region. |
| `other` | A real relationship sentence outside the selected target labels. |

Positive labels require a listed phrase rule plus non-empty, capitalization-derived subject and object spans. The `other` class contains real sentences with selected non-target cues (for example native-to or status-change wording), not examples made up for contrast. These labels are provisional and are not directly compatible with the current GA's four-label schema.

## Examples by class

### `naming`

- “They lead a Templar Knightly Order called the Battlelords.” — `Templar Knightly Order --called--> Battlelords`; page: `Lore:Citadel of Ebonarm`.
- “Early design documents for Daggerfall named Shandar as the God of War.” — `Daggerfall --named--> Shandar`; page: `Lore:Secunda`.

### `navigation`

- “The General Quarters leads to the Upper Quarters as well as Captain Carius' chambers and a supply room.” — `General Quarters --leads to--> Upper Quarters`; page: `Bloodmoon:An Island to the North`.
- “Door C leads outside to Pale Pass.” — `Door C --leads outside to--> Pale Pass`; page: `Oblivion:Serpent's Trail`.

### `appearance`

- “Odirniran appears in ESO as Barilzar's Tower.” — `Odirniran --appears in--> ESO`; page: `Morrowind:Odirniran (place)`.
- “Jauffre also appears in Castles, and in the Jaws of Oblivion card expansion for Legends.” — `Jauffre --also appears in--> Castles`; page: `Oblivion:Jauffre`.

### `lives_in`

- “Matthias Draconis lives in the Talos Plaza District of the Imperial City.” — `Matthias Draconis --lives in--> Talos Plaza District`; page: `Oblivion:Next of Kin`.
- “The final member of the Draconis family is Sibylla Draconis who lives in Muck Valley Cavern, southwest of Cheydinhal.” — `Sibylla Draconis --who lives in--> Muck Valley Cavern`; page: `Oblivion:Next of Kin`.

### `located_in`

- “Oran can be found in the Elven Nations Cornerclub in the Hlaalu canton plaza.” — `Oran --can be found in--> Elven Nations Cornerclub`; page: `Morrowind:Writ for Feruren Oran`.
- “Dagoth Odros can be found in the Dwemer Training Academy (Level 2), and holds the Amulet of Heartfire and Dagoth Odros's Key.” — `Dagoth Odros --can be found in--> Dwemer Training Academy`; page: `Morrowind:The Citadels of the Sixth House`.

### `leadership_rule`

- “Following the Imperial reorganization, Vvardenfell was ruled by the Grand Council in Ebonheart, which consisted of representatives from the main powers present on Vvardenfell: The three Great Houses Hlaalu, Redoran and Telvanni, the Tribunal Temple, the Imperial Commission and the Imperial Magistrate.” — `Vvardenfell --was ruled by--> Grand Council`; page: `Lore:Vvardenfell`.
- “As of the late Third Era, Queen Barenziah had abdicated in favor of her Uncle, King Hlaalu Athyn Llethan and House Hlaalu was ruled by Grandmaster Vedam Dren, also the Duke of Vvardenfell.” — `House Hlaalu --was ruled by--> Grandmaster Vedam Dren`; page: `Lore:House Hlaalu`.

### `membership`

- “Enemy Redguards will generally be encountered as Bandits (including Bandit Ringleaders), clad in light armor and wielding blunt weapons.” — `Bandits --including--> Bandit Ringleaders`; page: `Oblivion:Redguard`.
- “Enemy Nords will generally be encountered as Marauders (including Marauder Warlords), clad in heavy armor and wielding long blades.” — `Marauders --including--> Marauder Warlords`; page: `Oblivion:Nord`.

### `containment`

- “Hleran will also accept Greater Soul Gems containing Storm Atronach souls, such as the one that Galar Rothan upstairs sells.” — `Greater Soul Gems --containing--> Storm Atronach`; page: `Morrowind:Stronghold (Telvanni)`.
- “Take the tunnel leading northwest and you will find the Wooden Chest containing Shadowbanish Wine (W) and an occupant guarding it.” — `Wooden Chest --containing--> Shadowbanish Wine`; page: `Oblivion:Fort Vlastarus`.

### `province`

No examples met the selection criteria in this sample.

### `other`

- “With the Knights of the Nine official download installed, if you have spoken to The Prophet and become a Pilgrim in the Nine Divines faction, entering the undercroft will not be considered trespassing, and the guard will not attack you unless she sees you take the statuette.” — `Prophet --and become--> Pilgrim`; page: `Oblivion:The Elven Maiden`.
- “As she trod the road, she thought to herself how strange it was that such an uninhabited place as Cyrodiil had become the Imperial Province, seat of an Empire.” — `Cyrodiil --had become--> Imperial Province`; page: `Lore:2920, Second Seed (v5)`.

## Training/test split and leakage controls

The builder selects at most 16 examples per label. Before splitting, it connects examples that share a case-folded subject/object pair, an identical sentence, or the same normalized sentence template after replacing subject and object with placeholders. A connected group stays entirely in one split. Groups are assigned deterministically with the recorded seed; the split is approximately 80/20, not guaranteed to be exactly stratified. When a label has at least two independent selected groups, the builder ensures that it has at least one group in both splits.

The test set is not used by this builder to evolve the GA, select features, or tune weights. It is held out for future evaluation. A label with fewer than two independent groups cannot have meaningful training and test coverage; review the reported counts before use.

Low-count classes (fewer than 10 selected examples; use only as exploratory evidence): `navigation` (4), `membership` (4), `containment` (8). The threshold is a caution flag, not a statistical guarantee.

## Provenance and attribution

Each JSONL record preserves the source sentence and includes the dump filename/date, source page title and page ID, source page URL, namespace, subject, phrase, object, extraction evidence, label method, split seed, and example ID. The sentence text is reproduced from the dump without rewriting; the derived label and extracted spans are project annotations.

> Content derived from the Unofficial Elder Scrolls Pages (UESP), https://en.uesp.net/wiki/, sourced from its XML dump. UESP wiki text is identified as CC BY-SA 2.5, subject to UESP notices and policies. This project is not affiliated with or endorsed by UESP.

Licence reference: [CC BY-SA 2.5](https://creativecommons.org/licenses/by-sa/2.5/). Review `ATTRIBUTION.md` and UESP's content-specific notices and policies before redistributing. This attribution does not claim that underlying game text or other third-party material has the same licence.

## Uncertain and rejected examples

The builder retained 92 uncertain examples in `uesp_ga_manual_review_2026-11-29.jsonl`; they are not in either training or test. This review file is capped at 100 representative records. Ambiguous multi-relation sentences, invalid entity spans, map/table language, and technical/FAQ pages are flagged with reasons.

| Label | Rejected candidate observations | Review examples saved |
| --- | ---: | ---: |
| `naming` | 308 | 10 |
| `navigation` | 365 | 10 |
| `appearance` | 33 | 10 |
| `lives_in` | 36 | 10 |
| `located_in` | 70 | 10 |
| `leadership_rule` | 58 | 10 |
| `membership` | 49 | 10 |
| `containment` | 60 | 10 |
| `province` | 2 | 2 |
| `other` | 57 | 10 |

No province example met the strict subject/phrase/object rules in this sample. The first-stage report's province-related snippets include incidental uses and ambiguous extracted subjects; this class should remain untrained until examples are manually verified or a larger sample yields clear evidence.

## Limitations and review before GA integration

The sample is bounded and follows dump order, so it is not representative of the whole wiki. Automatic phrase matching and capitalization heuristics can still return a wrong subject or object; the labels are provisional, not verified by UESP. The manual-review file includes flagged candidates, but accepted rows should also be spot-checked against their source pages before integrating them into the GA. Classes with low or zero counts need more evidence.

The current GA labels are `province`, `lives in`, `located in`, and `other`; this dataset additionally proposes `naming`, `navigation`, `appearance`, `leadership_rule`, `membership`, and `containment`. Do not pass it to the current classifier until label compatibility and training examples are deliberately addressed. The existing GA, full-dump pipeline, database, and `knowledge_base.json` were not modified.

Source-family evidence: `docs/reports/uesp-relationship-families-2026-11-29.md`.
