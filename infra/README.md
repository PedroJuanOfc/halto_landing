# Deploying usehalto.com

Everything runs on the formwise VPS (`ssh formwise`). The public Caddy lives in
`formwise/infra` and is the only service publishing ports; it reaches this project's `web`
and `api` containers over the shared Docker network `edge`.

## First time

```bash
ssh formwise 'docker network inspect edge >/dev/null 2>&1 || docker network create edge'
rsync -az --delete --exclude node_modules --exclude dist --exclude .astro \
  --exclude .git --exclude 'api/.venv' --exclude .env ./ formwise:/opt/halto_landing/
ssh formwise 'cd /opt/halto_landing/infra && umask 077 && test -f .env || {
  echo "POSTGRES_PASSWORD=$(openssl rand -hex 32)" > .env
  echo "WAITLIST_SECRET=$(openssl rand -hex 32)" >> .env
  echo "PUBLIC_URL=https://usehalto.com" >> .env; }'
ssh formwise 'cd /opt/halto_landing/infra && docker compose up -d --build --remove-orphans'
```

Then deploy formwise's `infra/` (its Caddyfile has the `usehalto.com` blocks and its Caddy
joins `edge`).

## Updates

Same `rsync`, then `docker compose up -d --build --remove-orphans` in `/opt/halto_landing/infra`.

## Resend (owner)

Once the domain is verified in Resend, write the key without showing it:

```bash
read -rs "K?Resend key: "; echo
ssh formwise "cd /opt/halto_landing/infra && sed -i '/^RESEND_API_KEY=/d' .env && echo 'RESEND_API_KEY=$K' >> .env && chmod 600 .env"
unset K
ssh formwise 'cd /opt/halto_landing/infra && docker compose up -d api && docker compose exec api halto-waitlist send-pending'
```

## The list

```bash
ssh formwise 'cd /opt/halto_landing/infra && docker compose exec api halto-waitlist stats'
ssh formwise 'cd /opt/halto_landing/infra && docker compose exec api halto-waitlist export' > waitlist.csv
```
