-- Run once in Supabase: SQL Editor -> New query -> paste -> Run.
-- The app can only ADD reports. It cannot read, change or delete them.
-- You read them in the Supabase dashboard (Table Editor -> reports).

create table if not exists public.reports (
  id            bigint generated always as identity primary key,
  created_at    timestamptz not null default now(),
  kind          text not null check (kind in ('scam', 'missed_scam', 'false_alarm')),
  verdict       text check (verdict in ('red', 'amber', 'green')),
  sender        text check (char_length(sender) <= 200),
  claimed_company text check (char_length(claimed_company) <= 100),
  flags         text[] check (cardinality(flags) <= 20),
  confirmed_by_company boolean default false,
  email_text    text check (char_length(email_text) <= 20000),  -- only if the person agreed; personal details removed
  note          text check (char_length(note) <= 1000),
  status        text not null default 'new' check (status in ('new', 'approved', 'rejected'))
);

alter table public.reports enable row level security;

-- The app's public key may insert new reports only, and only with status 'new'.
drop policy if exists "app can add reports" on public.reports;
create policy "app can add reports" on public.reports
  for insert to anon
  with check (status = 'new');

-- No select, update or delete policies for anon: reports stay private to you.
-- Belt and braces: the app's role may only insert, and only these columns (it can't set status).
revoke all on public.reports from anon, authenticated;
grant insert (kind, verdict, sender, claimed_company, flags, confirmed_by_company, email_text, note)
  on public.reports to anon;
