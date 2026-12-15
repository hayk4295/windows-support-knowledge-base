# Windows Support Knowledge Base

An offline, searchable support runbook for common Windows 11 requests. The CLI
never executes instructions from an article, connects to a network, or changes
your device. Requires Python 3.10+ and no extra packages.

    python windows_kb.py list
    python windows_kb.py search "printer job stuck"
    python windows_kb.py show printer-queue
    python windows_kb.py list --area Networking --json

Search ranks articles by distinct matching words, then gives title and tags
more weight than troubleshooting steps. It matches words, not substrings,
and tolerates case and punctuation. Each article includes checks and an
escalation threshold. Use site-specific IT policy and avoid sharing private
system data in tickets outside approved systems.

To add content, copy `articles.json`, create an article with a unique
lowercase-hyphen ID, and point the CLI to it:

    python windows_kb.py --catalog my-articles.json list

Catalog fields: `id`, `title`, `area`, `summary`, `tags`, `steps`,
`escalate`, and `references`. References are displayed but never opened.
Exit 0 means a result was shown, 1 means no match, and 2 indicates invalid
input or a missing catalog.

## Exercise

Search for `printer job stuck`, read the top result, and draft a mock ticket
with the scope, error and next ownership step without inventing a resolution.

    python -m unittest discover -v
