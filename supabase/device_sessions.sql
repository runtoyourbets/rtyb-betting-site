-- Shared-login limit (Dec 4, 2026): each account can be signed in on 2 devices at a time.
-- A 3rd sign-in signs out the device used least recently. The Worker (/account/device, secret key)
-- is the only reader and writer: RLS on, no policies, so the site's public key can't touch it.
create table if not exists public.device_sessions (
  user_id    uuid not null references auth.users(id) on delete cascade,
  device_id  text not null,
  label      text,
  created_at timestamptz not null default now(),
  last_seen  timestamptz not null default now(),
  primary key (user_id, device_id)
);
alter table public.device_sessions enable row level security;
create index if not exists device_sessions_user_seen on public.device_sessions (user_id, last_seen desc);
