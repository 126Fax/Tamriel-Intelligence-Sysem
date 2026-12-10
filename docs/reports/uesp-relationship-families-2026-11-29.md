# Candidate Relationship Families (29 November 2026)

## Source and sample

- **Dump:** `uespwiki-2026-11-29-current.xml.bz2`
- **Snapshot date:** 2026-11-29
- **Path:** `/workspaces/Tamriel-Intelligence-Sysem/data/raw/uespwiki-2026-11-29-current.xml.bz2`
- **Pages read:** 8,327 XML records
- **Content pages analyzed:** 5,000
- **Record cap:** 50,000
- **Candidate observations:** 29,832
- **Distinct candidate phrases:** 22,667
- **Analysis runtime:** 25.26 seconds

This second-stage report re-runs the same bounded sample and candidate extractor as the first-stage report. It groups only phrase patterns listed below; it does not change or retrain the classifier.

## Grouping and counting

Family definitions were chosen after reviewing first-stage report examples and representative snippets for the matching phrases. Not every occurrence was manually checked; uncertain families are marked. A phrase is assigned to at most one family. Occurrences are the sum of those phrase frequencies; because each emitted subject–phrase–object observation has one exact phrase, it is not counted twice within this mapping. Distinct subject/object pairs are unioned within each family, case-insensitively, so a pair found with multiple phrase variants counts once for that family. Pair counts may overlap between different families and must not be added together.

Families are ranked by observed occurrence count, not confidence. The status labels are qualitative judgments from examples, not measured probabilities. The listed family set is a reviewed shortlist, not a classification of all 22,667 phrases.

## Ranked family summary

| Rank | Family | Observations | Distinct pairs | Phrase variants | Evidence status |
| ---: | --- | ---: | ---: | ---: | --- |
| 1 | Names and aliases | 555 | 486 | 10 | Promising candidate; manually verify |
| 2 | Navigation and destination | 377 | 342 | 7 | Promising candidate; manually verify |
| 3 | Appearance in a game or setting | 233 | 232 | 5 | Promising candidate; manually verify |
| 4 | Map labels and map coordinates | 218 | 218 | 1 | Uncertain / domain-specific |
| 5 | Map-table state and placement noise | 211 | 65 | 6 | Uncertain / likely formatting noise |
| 6 | Residence and physical location | 183 | 170 | 7 | Promising candidate; manually verify |
| 7 | Membership and containment | 123 | 105 | 3 | Uncertain / mixed |
| 8 | Status and title changes | 100 | 90 | 11 | Uncertain / mixed |
| 9 | Leadership and rule | 77 | 70 | 7 | Promising candidate; manually verify |
| 10 | Quoted 'name is' statements | 56 | 45 | 1 | Uncertain / invalid subject extraction |
| 11 | Ambiguous 'found in' phrases | 45 | 45 | 1 | Uncertain / mixed |
| 12 | Province-related descriptions | 37 | 33 | 34 | Uncertain / noisy |
| 13 | Origin and birthplace | 6 | 5 | 2 | Uncertain / low evidence |

Reviewed families cover 2,221 observations across 95 phrase variants. The remaining 27,611 observations across 22,572 phrases are intentionally ungrouped rather than guessed.

## Better-supported candidates (not formally validated)

### Names and aliases

**Evidence status:** Promising candidate; manually verify.

**Why grouped:** Examples include explicit aliases (Arena / The Elder Scrolls Chapter One) and entities described as being called or named something.

**Limitations:** Some examples are descriptions or ritual names rather than stable aliases, and the heuristic subject/object spans are not always the intended entities.

**Family totals:** 555 observations across 486 distinct subject/object pairs (pairs case-folded and deduplicated within this family).

**Included candidate phrases** (each phrase frequency and within-phrase distinct pairs):

- `named` — 164 observations; 135 distinct pairs
- `known as` — 106 observations; 95 distinct pairs
- `also known as` — 91 observations; 86 distinct pairs
- `called` — 83 observations; 73 distinct pairs
- `also called` — 51 observations; 47 distinct pairs
- `is called` — 17 observations; 16 distinct pairs
- `woman named` — 12 observations; 11 distinct pairs
- `is known as` — 11 observations; 11 distinct pairs
- `are known as` — 10 observations; 10 distinct pairs
- `sometimes called` — 10 observations; 9 distinct pairs

**Actual examples from the sample:**

- “The sole survivor, a Blade named Acilius Bolar, fled to Skyrim, where he fought a last stand against his Thalmor pursuers.” — possible pair: `Blade → Acilius Bolar`; phrase: `named`; page: `Lore:Blades`
- “The destruction of the town's Elder Statue caused an undead Ayleid Sorcerer-King named Celemaril Light-Bringer to be released from his ancient bindings in the Ayleid ruins beneath town, and the War...” — possible pair: `Ayleid Sorcerer-King → Celemaril Light-Bringer`; phrase: `named`; page: `Lore:Blades`
- “Varen Aquilarios — A former Emperor of Cyrodiil known as the Prophet.” — possible pair: `Cyrodiil → Prophet`; phrase: `known as`; page: `Lore:Cult of the Ancestor Moth`

### Navigation and destination

**Evidence status:** Promising candidate; manually verify.

**Why grouped:** The examples connect doors, gates, or named areas to destinations. This is a navigation edge, not the same relation as being located in a place.

**Limitations:** Entity spans can be map letters such as C or D, and the sample also contains causal uses of 'leads to' that were not included.

**Family totals:** 377 observations across 342 distinct subject/object pairs (pairs case-folded and deduplicated within this family).

**Included candidate phrases** (each phrase frequency and within-phrase distinct pairs):

- `leads to the zone` — 288 observations; 271 distinct pairs
- `leads to` — 41 observations; 37 distinct pairs
- `leads out of dungeon to` — 23 observations; 23 distinct pairs
- `leads outside to` — 8 observations; 8 distinct pairs
- `see leads to` — 8 observations; 8 distinct pairs
- `leads to the third zone` — 5 observations; 5 distinct pairs
- `leading back to` — 4 observations; 4 distinct pairs

**Actual examples from the sample:**

- “1 door (at C) leads to the zone Nagastani Sedorsel” — possible pair: `C → Nagastani Sedorsel`; phrase: `leads to the zone`; page: `Oblivion:Nagastani`
- “1 door (at C) leads to the zone Belletor's Folly Mines” — possible pair: `C → Belletor's Folly Mines`; phrase: `leads to the zone`; page: `Oblivion:Belletor's Folly`
- “The General Quarters leads to the Upper Quarters as well as Captain Carius' chambers and a supply room.” — possible pair: `General Quarters → Upper Quarters`; phrase: `leads to`; page: `Bloodmoon:An Island to the North`

### Appearance in a game or setting

**Evidence status:** Promising candidate; manually verify.

**Why grouped:** Examples explicitly say that places or groups appear in ESO or Online, which can describe a cross-game appearance.

**Limitations:** The extractor also finds ordinary appearances in a location or story; those are not necessarily game-presence facts.

**Family totals:** 233 observations across 232 distinct subject/object pairs (pairs case-folded and deduplicated within this family).

**Included candidate phrases** (each phrase frequency and within-phrase distinct pairs):

- `also appears in` — 165 observations; 165 distinct pairs
- `appears in` — 52 observations; 52 distinct pairs
- `also appeared in` — 9 observations; 9 distinct pairs
- `appears in this location in` — 4 observations; 4 distinct pairs
- `appeared in` — 3 observations; 3 distinct pairs

**Actual examples from the sample:**

- “Balmora also appears in ESO.” — possible pair: `Balmora → ESO`; phrase: `also appears in`; page: `Morrowind:Balmora`
- “Ald'ruhn also appears in ESO.” — possible pair: `Ald'ruhn → ESO`; phrase: `also appears in`; page: `Morrowind:Ald'ruhn`
- “Assalkushalit appears in ESO as Kushalit Sanctuary.” — possible pair: `Assalkushalit → ESO`; phrase: `appears in`; page: `Morrowind:Assalkushalit`

### Residence and physical location

**Evidence status:** Promising candidate; manually verify.

**Why grouped:** Examples describe characters living in or being found in places, and buildings or sites situated in regions.

**Limitations:** The phrase can omit a subject or include modifiers; 'found in' alone was excluded because examples mix people with filenames and technical text.

**Family totals:** 183 observations across 170 distinct subject/object pairs (pairs case-folded and deduplicated within this family).

**Included candidate phrases** (each phrase frequency and within-phrase distinct pairs):

- `can be found in` — 73 observations; 72 distinct pairs
- `located in` — 36 observations; 36 distinct pairs
- `lives in` — 27 observations; 21 distinct pairs
- `is located in` — 16 observations; 15 distinct pairs
- `who lives in` — 15 observations; 11 distinct pairs
- `is found in` — 9 observations; 9 distinct pairs
- `commoner who lives in` — 7 observations; 7 distinct pairs

**Actual examples from the sample:**

- “Sharn gra-Muzgob can be found in the Balmora Mages Guild.” — possible pair: `Muzgob → Balmora Mages Guild`; phrase: `can be found in`; page: `Morrowind:Gra-Muzgob Informant`
- “Master Baladas can be found in Arvs-Drelen in Gnisis and will give you his vote if his disposition is 40 or higher.” — possible pair: `Master Baladas → Arvs-Drelen`; phrase: `can be found in`; page: `Morrowind:Telvanni Hortator`
- “The Cathedral of Akatosh located in Kvatch is overseen by the Primate, otherwise known as the Bishop.” — possible pair: `Akatosh → Kvatch`; phrase: `located in`; page: `Lore:Akatosh Chantry`

### Leadership and rule

**Evidence status:** Promising candidate; manually verify.

**Why grouped:** Examples connect groups or houses to named leaders, such as House Hlaalu being ruled by Grandmaster Vedam Dren.

**Limitations:** Passive constructions and long sentences can cause the heuristic to choose the wrong subject span.

**Family totals:** 77 observations across 70 distinct subject/object pairs (pairs case-folded and deduplicated within this family).

**Included candidate phrases** (each phrase frequency and within-phrase distinct pairs):

- `led by` — 49 observations; 45 distinct pairs
- `was ruled by` — 15 observations; 15 distinct pairs
- `ruled by` — 3 observations; 3 distinct pairs
- `was led by` — 3 observations; 3 distinct pairs
- `who were led by` — 3 observations; 2 distinct pairs
- `and is ruled by` — 2 observations; 1 distinct pairs
- `army led by` — 2 observations; 2 distinct pairs

**Actual examples from the sample:**

- “As they had the intent to cause violence, the Hour Order, led by Sister Severa retaliated and slaughtered half of the crowd.” — possible pair: `Hour Order → Sister Severa`; phrase: `led by`; page: `Lore:Akatosh Chantry`
- “The Alessians were no strangers to suppressing rebellions, but when western Cyrodiil, led by Rislav Larich, successfully broke away from the Empire in , it spelled the beginning of the end.” — possible pair: `Cyrodiil → Rislav Larich`; phrase: `led by`; page: `Lore:Alessian Order`
- “As of the late Third Era, Queen Barenziah had abdicated in favor of her Uncle, King Hlaalu Athyn Llethan and House Hlaalu was ruled by Grandmaster Vedam Dren, also the Duke of Vvardenfell.” — possible pair: `House Hlaalu → Grandmaster Vedam Dren`; phrase: `was ruled by`; page: `Lore:House Hlaalu`


## Uncertain, noisy, or low-evidence candidates

### Map labels and map coordinates

**Evidence status:** Uncertain / domain-specific.

**Why grouped:** Both retained examples describe a map marker being given a display name.

**Limitations:** The extracted subject is a map symbol such as M, so this is not yet a general entity relationship.

**Family totals:** 218 observations across 218 distinct subject/object pairs (pairs case-folded and deduplicated within this family).

**Included candidate phrases** (each phrase frequency and within-phrase distinct pairs):

- `on map is named` — 218 observations; 218 distinct pairs

**Actual examples from the sample:**

- “This location's map marker (M on map) is named Serpent's Trail (editor name SerpentsTrailMapMarker).” — possible pair: `M → Serpent's Trail`; phrase: `on map is named`; page: `Oblivion:Serpent's Trail`
- “This location's map marker (M on map) is named Nagastani (editor name NagastaniMapMaker).” — possible pair: `M → Nagastani`; phrase: `on map is named`; page: `Oblivion:Nagastani`

### Map-table state and placement noise

**Evidence status:** Uncertain / likely formatting noise.

**Why grouped:** Examples are map-table records such as an Iron Gate opened remotely at F or a monster variety locked at map location B.

**Limitations:** These are often game mechanics or table fields, and extracted pairs such as Dibella to W do not represent ordinary semantic relations.

**Family totals:** 211 observations across 65 distinct subject/object pairs (pairs case-folded and deduplicated within this family).

**Included candidate phrases** (each phrase frequency and within-phrase distinct pairs):

- `variety locked at location` — 63 observations; 8 distinct pairs
- `is at location` — 55 observations; 18 distinct pairs
- `opened remotely at` — 54 observations; 22 distinct pairs
- `are at locations` — 16 observations; 4 distinct pairs
- `non respawning at location` — 12 observations; 12 distinct pairs
- `chance of appearing at location` — 11 observations; 1 distinct pairs

**Actual examples from the sample:**

- “1 boss-level Ayleid Reliquary (Monster variety; locked) at location B on map” — possible pair: `Monster → B`; phrase: `variety locked at location`; page: `Oblivion:Nagastani`
- “1 boss-level Coffin (Vampire variety; locked) at location B on map” — possible pair: `Vampire → B`; phrase: `variety locked at location`; page: `Oblivion:Barren Cave`
- “Wayshrine of Dibella is at location W on map” — possible pair: `Dibella → W`; phrase: `is at location`; page: `Oblivion:Fort Carmala`

### Membership and containment

**Evidence status:** Uncertain / mixed.

**Why grouped:** Examples show list membership (Speakers including Bellamont) and containment (a chest contains an item).

**Limitations:** The directions differ and some snippets are technical documentation, so these may need separate relation labels.

**Family totals:** 123 observations across 105 distinct subject/object pairs (pairs case-folded and deduplicated within this family).

**Included candidate phrases** (each phrase frequency and within-phrase distinct pairs):

- `including` — 54 observations; 51 distinct pairs
- `contains` — 45 observations; 40 distinct pairs
- `containing` — 24 observations; 14 distinct pairs

**Actual examples from the sample:**

- “The remaining Speakers, including Bellamont and the newcomer, went to the Night Mother's crypt beneath the Lucky Old Lady statue in Bravil to seek her guidance.” — possible pair: `Speakers → Bellamont`; phrase: `including`; page: `Lore:Dark Brotherhood`
- “According to Cicero's journal, the political and social chaos that was engulfing Cyrodiil and the Empire allowed a massive gang war in Bravil to rage unhindered, leading to the death of a few membe...” — possible pair: `Brotherhood → Listener`; phrase: `including`; page: `Lore:Dark Brotherhood`
- “The PlaneList Section contains PlaneCount Plane Structure elements describing the geometry of the 3D Object Record.” — possible pair: `PlaneList Section → PlaneCount Plane Structure`; phrase: `contains`; page: `Daggerfall Mod:ARCH3D.BSA`

### Status and title changes

**Evidence status:** Uncertain / mixed.

**Why grouped:** Some examples describe people or groups gaining a title or changing identity, such as Verano becoming Grandmaster.

**Limitations:** Other examples are game instructions, transformations, or narrative events; 'become' is too broad to be one relationship without context.

**Family totals:** 100 observations across 90 distinct subject/object pairs (pairs case-folded and deduplicated within this family).

**Included candidate phrases** (each phrase frequency and within-phrase distinct pairs):

- `became` — 42 observations; 40 distinct pairs
- `to become` — 11 observations; 9 distinct pairs
- `you become` — 9 observations; 9 distinct pairs
- `had become` — 7 observations; 6 distinct pairs
- `and become` — 6 observations; 5 distinct pairs
- `who became` — 6 observations; 6 distinct pairs
- `and became` — 4 observations; 4 distinct pairs
- `became known as` — 4 observations; 4 distinct pairs
- `become` — 4 observations; 3 distinct pairs
- `you have become` — 4 observations; 4 distinct pairs
- `became the new` — 3 observations; 3 distinct pairs

**Actual examples from the sample:**

- “hree hundred years ago, when Katariah became Empress, the first and only to rule all of Tamriel, she faced opposition from the Imperial Council.” — possible pair: `Katariah → Empress`; phrase: `became`; page: `Lore:The Armorer's Challenge`
- “Other petty kingdoms and duchies created their own knightly order, and the Knights of the Dragon became Daggerfall's militia.” — possible pair: `Dragon → Daggerfall's`; phrase: `became`; page: `Lore:Knights of the Dragon`
- “Most would follow the flight of the God of Magic to become the Magna Ge, but some of those present chose instead to stay in the new world and keep working on it so it wouldn't die.” — possible pair: `Magic → Magna Ge`; phrase: `to become`; page: `Lore:Daedra`

### Quoted 'name is' statements

**Evidence status:** Uncertain / invalid subject extraction.

**Why grouped:** The retained examples are quoted first-person introductions, not subject-to-name facts in the form extracted.

**Limitations:** The example pair starts with 'My', showing that capitalization-based entity identification is insufficient here.

**Family totals:** 56 observations across 45 distinct subject/object pairs (pairs case-folded and deduplicated within this family).

**Included candidate phrases** (each phrase frequency and within-phrase distinct pairs):

- `name is` — 56 observations; 45 distinct pairs

**Actual examples from the sample:**

- “"My name is Master Combova," said the fellow, nudging the witch next to him.” — possible pair: `My → Master Combova`; phrase: `name is`; page: `Lore:The Four Suitors of Benitah`
- “"My name is Hoennig Groevinger, and I live in these woods."” — possible pair: `My → Hoennig Groevinger`; phrase: `name is`; page: `Lore:Oelander's Hammer`

### Ambiguous 'found in' phrases

**Evidence status:** Uncertain / mixed.

**Why grouped:** One example places Ordinators in a dungeon wing, while another says a file contains a dungeon-block filename.

**Limitations:** The same wording covers physical location and technical-file inclusion; it was excluded from the more reliable location family.

**Family totals:** 45 observations across 45 distinct subject/object pairs (pairs case-folded and deduplicated within this family).

**Included candidate phrases** (each phrase frequency and within-phrase distinct pairs):

- `found in` — 45 observations; 45 distinct pairs

**Actual examples from the sample:**

- “Creates a dungeon block filename (RDB) found in the Blocks.bsa file.” — possible pair: `RDB → Blocks`; phrase: `found in`; page: `Daggerfall Mod:DFRemake/Resource - RMMakeDungeonBlockFilename`
- “Be careful, as they will both likely be killed by the Ordinators found in the Right Wing, so if you forget to loot their bodies and leave the shrine you may permanently lose these Sanguine items wh...” — possible pair: `Ordinators → Right Wing`; phrase: `found in`; page: `Morrowind:Ald Daedroth`

### Province-related descriptions

**Evidence status:** Uncertain / noisy.

**Why grouped:** A small group of snippets genuinely describes provinces, including Cyrodiil as a province in Tamriel.

**Limitations:** Other examples are incidental uses such as 'taking advantage of the province's weakened state'; the broad word match does not establish a province-of relation.

**Family totals:** 37 observations across 33 distinct subject/object pairs (pairs case-folded and deduplicated within this family).

**Included candidate phrases** (each phrase frequency and within-phrase distinct pairs):

- `forested province in southwestern` — 3 observations; 1 distinct pairs
- `is a province in south central` — 2 observations; 2 distinct pairs
- `advantage of the province's weakened state` — 1 observations; 1 distinct pairs
- `after the province was conquered by` — 1 observations; 1 distinct pairs
- `and observed across the province of` — 1 observations; 1 distinct pairs
- `are the province of` — 1 observations; 1 distinct pairs
- `assigned to each province of` — 1 observations; 1 distinct pairs
- `based on the province in` — 1 observations; 1 distinct pairs
- `became a province of` — 1 observations; 1 distinct pairs
- `control over the province and allowed` — 1 observations; 1 distinct pairs
- `controlled every province of` — 1 observations; 1 distinct pairs
- `focusing on the other provinces` — 1 observations; 1 distinct pairs
- `found within the province of` — 1 observations; 1 distinct pairs
- `is divided into provinces` — 1 observations; 1 distinct pairs
- `is home to nine distinct provinces` — 1 observations; 1 distinct pairs
- `looked to provinces outside` — 1 observations; 1 distinct pairs
- `monarch renaming the province` — 1 observations; 1 distinct pairs
- `of the province is inhabited by` — 1 observations; 1 distinct pairs
- `peoples is the northeastmost province of` — 1 observations; 1 distinct pairs
- `province became occupied by` — 1 observations; 1 distinct pairs
- `province had passed to` — 1 observations; 1 distinct pairs
- `province located in the western` — 1 observations; 1 distinct pairs
- `province of extended lineages of civilized` — 1 observations; 1 distinct pairs
- `province was in` — 1 observations; 1 distinct pairs
- `province was now known as` — 1 observations; 1 distinct pairs
- `province were supposedly still inhabited by` — 1 observations; 1 distinct pairs
- `rumors circulating in the province of` — 1 observations; 1 distinct pairs
- `settlement within provinces inhabited by` — 1 observations; 1 distinct pairs
- `solidified the province's integration into` — 1 observations; 1 distinct pairs
- `took over the province and established` — 1 observations; 1 distinct pairs
- `was integrated into the province of` — 1 observations; 1 distinct pairs
- `was the province's center for` — 1 observations; 1 distinct pairs
- `which contained the province's records from` — 1 observations; 1 distinct pairs
- `who came to the province from` — 1 observations; 1 distinct pairs

**Actual examples from the sample:**

- “The Bosmer (formerly the Boiche) are the Elven clan-folk of Valenwood, a forested province in southwestern Tamriel.” — possible pair: `Valenwood → Tamriel`; phrase: `forested province in southwestern`; page: `Lore:Bosmer`
- “The Bosmer are the Elven clan-folk of Valenwood, a forested province in southwestern Tamriel.” — possible pair: `Valenwood → Tamriel`; phrase: `forested province in southwestern`; page: `Oblivion:Wood Elf`
- “Cyrodiil, sometimes shortened to Cyrod (and also known as the Imperial Province, Dragon Empire, Red King, Starry Heart of Nirn, or Seat of Sundered Kings), is a province in south-central Tamriel th...” — possible pair: `Sundered Kings → Tamriel`; phrase: `is a province in south central`; page: `Lore:Cyrodiil`

### Origin and birthplace

**Evidence status:** Uncertain / low evidence.

**Why grouped:** Examples include Magma Scamps being native to the Deadlands and Tiber Septim being born in Atmora.

**Limitations:** Only a few observations were found. One 'born in' example describes a movement rather than a person, so the two phrases may not be equivalent.

**Family totals:** 6 observations across 5 distinct subject/object pairs (pairs case-folded and deduplicated within this family).

**Included candidate phrases** (each phrase frequency and within-phrase distinct pairs):

- `are native to` — 3 observations; 3 distinct pairs
- `was born in` — 3 observations; 2 distinct pairs

**Actual examples from the sample:**

- “Magma Scamps are native to the Deadlands.” — possible pair: `Magma Scamps → Deadlands`; phrase: `are native to`; page: `Lore:Mehrunes Dagon`
- “There are two major theories: one claiming the Nedes are native to Tamriel, and another claiming they migrated to Tamriel from Atmora:” — possible pair: `Nedes → Tamriel`; phrase: `are native to`; page: `Lore:Nede`
- “Regardless of the origin, it is agreed that the True Way was born in High Rock.” — possible pair: `True Way → High Rock`; phrase: `was born in`; page: `Lore:Breton`

## Existing GA and pipeline context

The current GA labels are `province`, `lives in`, `located in`, and `other`. Its phrase features include province, lives-in, located-in, native-to, capital-of, and founded-in cues. The full bottom-up pipeline also uses explicit sentence patterns for `province`, `lives in`, and `located in`. This is context only; none of those components were changed.

## Suggested next GA investigation

Do not add classes or change the GA from frequency counts alone. For a small, manually labelled follow-up set, investigate `can be found in` as a location feature, `appears in` as a separate cross-game feature, and `known as` / `also known as` as a possible alias feature. Keep `leads to` as a distinct navigation relation rather than merging it with location. Use held-out examples for each proposed feature and retain an `other` class. These are candidates for testing, not validated new classes.

## Limitations

The sample is bounded and follows dump order; it is not a random or representative sample of all UESP content. Subject/object spans come from capitalization heuristics, not entity linking. Several examples show wrong or incomplete spans, boilerplate, game tables, or technical text. A phrase can have multiple meanings, and frequency does not measure relationship correctness. Human review and separately labelled training and held-out examples are needed before any GA change.

The dump, full-dump extractor, GA classifier, database, and `knowledge_base.json` were not modified.

See the first-stage evidence in `docs/reports/uesp-relationship-phrases-2026-11-29.md`.
