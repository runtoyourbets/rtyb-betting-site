-- Admin password lockout (Dec 4, 2026): 3 wrong tries from one connection lock it out for
-- 15 minutes. The Worker (secret key) is the only reader and writer: RLS on, no policies.
create table if not exists public.admin_lockouts (
  ip           text primary key,
  fails        int not null default 0,
  locked_until timestamptz,
  updated_at   timestamptz not null default now()
);
alter table public.admin_lockouts enable row level security;
