# Review nits (F05-T18)

| File | Problem | Suggested fix | Status |
| --- | --- | --- | --- |
| zorzo-site `src/styles/styles.css` (answer panel rules, phone block) | The answer panel's secondary-text tier has no single definition: six base rules repeat `calc(11 * var(--px))` and the phone block lists the 12 px override selector by selector (`.ans-sources h4` in a separate line), which is how the restart link and the contact options were missed (simplify, altitude). | One custom property for the tier (e.g. `--ans-sec`), used by the six base rules, with one phone override; a later secondary text then gets the phone size by default. | open |
| zorzo-site `src/styles/styles.css` `.card` | With the fill at .92/.95 alpha, `backdrop-filter: blur(8px)` blurs a backdrop that barely shows, a compositor pass per card on every frame it moves (simplify, efficiency). The plan keeps the blur. | Drop the two blur declarations if a later visual check finds no difference. | open |
