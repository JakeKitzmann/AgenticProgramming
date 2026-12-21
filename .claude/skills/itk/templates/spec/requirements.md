---
spec: <slug>
phase: requirements
status: draft
approved:
---

# Requirements — <Feature name>

## Overview
<One paragraph: the problem, who has it, and what success looks like.>

## Data & physical space
- **Modality / source:** <CT, MR, microscopy, …>
- **Dimension & pixel type(s):** <3D float, 2D unsigned char, …>
- **Formats in / out:** <NRRD, NIfTI, DICOM series, MHA, …>
- **Physical space:** <spacing/origin/direction matter? orientation (e.g. LPS)? anisotropic voxels?>
- **Types to wrap for Python:** <pixel types × dimensions the scripts will call with>

## User stories & acceptance criteria

### Story 1 — <short name>
As a <role>, I want <capability>, so that <benefit>.

- **R1.1** WHEN <trigger> THE SYSTEM SHALL <response>.
- **R1.2** IF <unwanted condition> THEN THE SYSTEM SHALL <response>.

## Outputs & validation
- **Outputs:** <images (type, format), measurements (units), figures>
- **Validation:** <how correctness is judged: reference segmentation, known value, visual review>

## Non-functional requirements
- **NFR1** <performance / memory / platform constraint>

## Out of scope
- <explicitly excluded>

## Open questions
- <unknowns to resolve before approval>

## Changelog
- <YYYY-MM-DD> Initial draft.
