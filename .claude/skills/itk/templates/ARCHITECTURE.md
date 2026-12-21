# @PROJECT_NAME@ — architecture

The whole pipeline, from input data to outputs. **Update this diagram in the same change as any pipeline change**: a module, filter, approved tier-2 step or script added, removed, reordered or rewired. Conventions: `reference/diagrams.md` in the ITK skill.

```mermaid
flowchart LR
  %% inputs: ([...])   composite filters: [itk::Name<br/>modules/Module]
  %% tier-2 steps: {{lib.function}}   scripts: [[scripts/name.py]]   outputs: [/file/]
  in([input image]) --> f1[itk::FilterName<br/>modules/ModuleName] --> out[/output image/]
  f1 --> s1[[scripts/name.py]] --> fig[/name_outputs/result.png/]
```

## Components
| Node | Kind | Where | Spec |
|---|---|---|---|
| `itk::FilterName` | composite filter | `modules/ModuleName` | `specs/<slug>/design.md` |

## Changelog
- @DATE@ Project initialised (no pipeline yet).
