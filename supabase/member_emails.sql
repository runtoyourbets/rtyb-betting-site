-- Member emails (Chris, Dec 4): the Worker's 10-minute timer sends each email once and records it here.
-- Run once in Supabase > SQL Editor. Safe to run again.
alter table public.profiles add column if not exists welcome_sent_at timestamptz;
alter table public.profiles add column if not exists premium_welcome_sent_at timestamptz;
alter table public.profiles add column if not exists followup_sent_at timestamptz;

-- when the account was made (the day-5 email counts from it); filled from Supabase Auth for existing rows
alter table public.profiles add column if not exists created_at timestamptz;
update public.profiles p set created_at = u.created_at from auth.users u where u.id = p.id and p.created_at is null;
alter table public.profiles alter column created_at set default now();

-- members who joined before these emails existed don't get a surprise Welcome or Premium welcome today
-- (they can still get the day-5 newsletter note once they're 5 days old, if they aren't on the Running Tab)
update public.profiles set welcome_sent_at = now() where welcome_sent_at is null;
update public.profiles set premium_welcome_sent_at = now() where premium_welcome_sent_at is null and plan = 'premium';
