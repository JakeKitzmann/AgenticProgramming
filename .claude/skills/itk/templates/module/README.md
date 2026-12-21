# @MODULE@

`itk::@FILTER@` — <one paragraph: what it does and which existing ITK filters it chains.>

## How it works
Copied from the spec's `design.md` (the design is the source). Update both when the internals change.

```mermaid
flowchart LR
  in([input: itk::Image&lt;float, 3&gt;]) --> a[FilterA<br/>param = value]
  a --> b[FilterB<br/>param = value]
  b --> out([output: itk::Image&lt;unsigned char, 3&gt;])
  %% approved hand-coded piece (if any): h[piece<br/>approval B 2026-..]:::hand
  %% classDef hand stroke-dasharray: 5 5
```

## Parameters
| Parameter | Type | Default | Forwarded to |
|---|---|---|---|
| `<Param>` | `<type>` | `<value>` | `<FilterA>::Set<Param>` |

## Wrapped types
<pixel types × dimensions>. Python: `itk.<filter_snake>(image, <param>=…)`.
