# Halto landing: working notes for Claude

The marketing site and waitlist for **Halto**, a voice-first workout tracker (log sets by
talking; always dark, equipment drawings). Served at **usehalto.com** from the owner's VPS.
The app itself lives in the sibling repo `~/dev/projects/formwise` (code still says
`formwise`); the plan for this site is `formwise/docs/tasks/40-landing-page.md`. Read it
before working here.

## How we work

- **Talk to the user in Brazilian Portuguese.** Everything in the repo (code, comments, docs,
  commit messages) is in **English**. Page copy is Portuguese first, English at `/en`.
- **Git:** one branch per piece of work (`feature/...`, `fix/...`, `docs/...`) cut from
  `develop`; atomic commits in Conventional Commits style (`feat(site): ...`); **never add
  Claude attribution** (no `Co-Authored-By`, no "Generated with"). Merge into `develop` once
  checks pass; `main` only when the user asks.
- **Reports:** never publish claude.ai artifacts or docs (the Claude account belongs to the
  user's employer). Visual or summary reports go to a **PDF in `~/Documents/Formwise/`**
  (HTML printed with headless Chrome), then open it.
- **Secrets:** never ask for tokens or keys in chat. Give the user a command that reads them
  hidden (`read -rs`) and writes the `.env` file; check them only by format, length or hash.
  This repo is **public**: no secrets, no personal data, no real user data in it, ever.
- Ask before decisions that are the user's (scope, product behavior, anything irreversible).

## Hosting

- VPS: `ssh formwise` (`168.231.90.75`). Caddy lives in `formwise/infra` and is the only
  service publishing ports (80/443). This site's services join a shared external Docker
  network with Caddy and are deployed under `/opt/halto_landing`.
- Never publish Postgres or the waitlist API ports.
- No third-party analytics or trackers.
