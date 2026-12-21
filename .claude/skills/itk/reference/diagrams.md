# Diagrams

Both diagrams are **Mermaid in Markdown**: no images, no extra tools. They're part of the work, not an afterthought. A change that alters the pipeline or a filter isn't finished until its diagram matches.

## 1. `ARCHITECTURE.md`: the whole pipeline
Lives at the project root, created by `init-project.sh`.

**Node conventions** (`flowchart LR`):
| Thing | Shape | Example |
|---|---|---|
| Input data | stadium | `ct([CT volume .nrrd])` |
| Composite filter | rectangle, class + module | `lm[itk::LungMaskImageFilter<br/>modules/LungSegmentation]` |
| Approved tier-2 step | hexagon | `reg{{ants.registration SyN}}` |
| Script | subroutine | `s[[scripts/segment_lungs.py]]` |
| Output | parallelogram | `m[/lung_mask.nrrd/]` |

**Update it whenever** a module, filter, tier-2 step or script is added, removed, reordered or rewired. Do it in the same change, and also:
- update the Components table
- add a dated line to `## Changelog`
- say "ARCHITECTURE.md updated: <what>" in the Phase 3 gate summary

Example:
```mermaid
flowchart LR
  ct([CT volume .nrrd]) --> lm[itk::LungMaskImageFilter<br/>modules/LungSegmentation]
  lm --> m[/lung_mask.nrrd/]
  lm --> s[[scripts/segment_lungs.py]] --> fig[/segment_lungs_outputs/result.png/]
```

## 2. One diagram per composite filter
For every new algorithm (composite filter):
1. Draw its internals in the spec's `design.md` under "Composite filter(s)". **This is the source.**
2. Copy the same block into `modules/<Module>/README.md`. `new-module.sh` creates that README from the template.
3. When the internal filters, their order or the parameters change, update the design first, then copy it to the README again.

Show: the input image type → each internal ITK filter in order, with its key parameter values → the output image type. Draw an approved hand-coded piece (approval B) dashed, with its approval date. Example:
```mermaid
flowchart LR
  in([itk::Image&lt;float,3&gt;]) --> g[SmoothingRecursiveGaussianImageFilter<br/>sigma = Sigma]
  g --> o[OtsuThresholdImageFilter<br/>inside = 0, outside = 1]
  o --> out([itk::Image&lt;unsigned char,3&gt;])
```

## Checked by `pixi run Doctor` (warnings)
- `ARCHITECTURE.md` is missing, or has no Mermaid block.
- A `modules/<Name>` isn't mentioned in `ARCHITECTURE.md`.
- A `modules/<Name>/README.md` is missing, or has no Mermaid block.
