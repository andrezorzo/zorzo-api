# Review nits left for later

Findings the F02-T01 reviews rated as nits, left out of the PR on purpose: none of them changes behaviour
today. A later cleanup task picks them up. zorzo-site findings are listed here too.

| File | Problem | Suggested fix | Status |
| --- | --- | --- | --- |
| `apps/dashboard/pages/views.py` | Citations are numbered by position in the retrieval hits (the plan's "Citations" decision), while the site numbers them by first use among the claims it shows, so the same answer can show different `[n]` on the site and on its trace page. | Owner call: align the numbering in a later task, or note it in the spec. | open |
| `apps/dashboard/pages/views.py` | A valid UUID in any spelling (upper case, no dashes, braces, `urn:uuid:`) opens the trace, as the plan says, so one trace can sit under several edge-cache keys; removal has to age out of each. | Redirect a non-canonical spelling to the canonical URL (301), keeping the plan's "a valid UUID is looked up". | open |
| `apps/dashboard/pages/urls.py` | `<str:trace_id>` doesn't match `/`, so `/dash/t/a/b` gets Django's default 404 without the notice page or the `Cache-Control` header. | Use a `path` converter and send anything that isn't a UUID to the expired page. | open |
| `apps/dashboard/pages/views.py` | With under a minute left the header reads "the link expires in 0 minutes", and the page stays cached up to `DASH_CACHE_TTL` past expiry. | Say "in less than a minute", or cap `max-age` at the time left. | open |
| `infra/compose.yaml` | The local `dashboard` service runs with `APP_ENV: local` (DEBUG on), so django-csp leaves the policy off 404 pages and a 500 shows the debug page; a header check through compose differs from production. | Note in `manual-check.md` that headers are checked against a non-DEBUG run, or give the service a non-DEBUG local mode. | open |
| zorzo-site `tools/serve.py` | Only GET and POST are forwarded and only under `/dash/`, so `HEAD /dash/t/<id>` and a bare `/dash` hit the static server. | Add `do_HEAD` and match the bare `/dash` prefix. | open |
| `tests/conftest.py` | With `LOGGING_CONFIG = None` in the in-process setup, the dashboard's `LOGGING` dict is never applied in a test, so a config `dictConfig` rejects would only fail at boot. | A small test that runs `logging.config.dictConfig(settings.LOGGING)`. | open |
| `tests/dashboard/test_trace_page.py`, static paths | The test asserts at least one `/dash/static/` link, so losing one of the two stylesheets still passes; `url()` references inside `fonts.css` aren't checked. | Assert both expected hashed names are present, and check the collected `fonts.css` `url()`s exist. | open |
| `tests/dashboard/test_trace_page.py` | No test pins the plan's rule that another spelling of an existing UUID opens the trace with 200. | Assert 200 for `canonical.upper()` and the no-dash form. | open |
| `apps/dashboard/pages/templates/pages/trace.html` | The "fallback" badge is an untranslated literal (the same word in Portuguese). | Mark it for translation. | open |
