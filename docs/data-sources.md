# Data sources and licensing notes

## UESP wiki dump

The primary external source for Elder Scrolls lore data is the Unofficial Elder Scrolls Pages (UESP) wiki.

- **Source site:** https://en.uesp.net/wiki/
- **Dump portal:** https://dumps.uesp.net/
- **Copyright and ownership policy:** https://en.uesp.net/wiki/UESPWiki:Copyright_and_Ownership
- **Attribution:** [ATTRIBUTION.md](../ATTRIBUTION.md)

The pipeline imports compressed XML, stores source pages and evidence in SQLite, and runs bottom-up extraction/analysis to produce structured records for top-down retrieval. Generated databases and exports can contain material derived from wiki pages.

A development environment has used a dump named `uespwiki-2026-11-01-current.xml.bz2`. This filename is a snapshot identifier, not a statement that it is the latest UESP release. For future runs, record the actual dump filename, retrieval date, and checksum where possible.

## Licence and attribution

UESP wiki text is identified as available under Creative Commons Attribution-ShareAlike 2.5 (CC BY-SA 2.5). See the [licence deed](https://creativecommons.org/licenses/by-sa/2.5/) and UESP's own policy for scope and exceptions.

CC BY-SA conditions may apply to redistributed adaptations of covered content. Do not assume it applies to images, game assets, trademarks, or all underlying Elder Scrolls intellectual property. Attribution alone does not necessarily resolve every rights issue.

The repository's own source-code licence has not been selected here. This document does not license the project's code or claim to relicense third-party content. Review the legal position before redistributing substantial database or extracted text.

## Provenance expectations

Where feasible, preserve:
- UESP page title and source URL
- Original page/revision identifiers, when available
- Dump filename or snapshot date
- Import/processing date
- Source evidence and transformations applied

This is a technical provenance guideline, not a substitute for required attribution.
