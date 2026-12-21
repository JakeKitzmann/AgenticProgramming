# @NAME@

**Date implemented:** @DATE@
**Script:** [`@NAME@.py`](@NAME@.py) · run with `pixi run Run @NAME@`

## Implementation
<!-- What the script does, step by step: inputs, processing, outputs. -->
1. Reads `<input>` (<dimension>, <pixel type>, spacing <…>).
2. Runs `<filter>` with <parameters>.
3. Saves `<figure>` and prints <values>.

## Algorithms
| Filter | Kind | Key parameters | Guide section |
|---|---|---|---|
| `itk.<Name>ImageFilter` | custom composite (modules/<Module>) | <param = value> | §8.6 Composite Filter |
| `itk.<builtin>` | ITK built-in | <param = value> | <NNN Section> |

## Outputs
<!-- Filled in ONLY from a real run (`pixi run Run @NAME@`). Never written by hand in advance.
     Paste stdout exactly: it starts with the provenance block (and a WARNING line if the code was uncommitted).
     Full record: @NAME@_outputs/provenance.json -->
_Not run yet._

## Changelog
- @DATE@ Implemented.
