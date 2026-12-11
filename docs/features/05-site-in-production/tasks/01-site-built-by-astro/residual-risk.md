# Residual risk (F05-T01)

| Risk | Why it is accepted | What would show it |
| --- | --- | --- |
| The root redirect to `/pt/` keeps the hash but drops the query string (T32-71). | Nothing on the site reads a query parameter but `lang`. | Analytics or a campaign that reads a query parameter. (F02-T32) |
| Blog pages load the whole home stylesheet, and `fonts.css` is a separate render-blocking request (T32-78). | A performance item to measure first; the split changes every page's head. | A post-launch Web Vitals or Lighthouse check flagging render-blocking CSS. (F02-T32) |
